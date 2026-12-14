"""API-вьюхи игры "Го".

Уровни доступа:
  - гость (AllowAny):        GET /api/leaderboard/, GET /api/chat/,
                             GET /api/profile/<id>/public/
  - авторизованный (JWT):    профиль, сохранение/загрузка игры, POST чата
  - администратор:           всё через /admin/
"""
import secrets
import string

from django.contrib.auth.models import User
from django.db.models import Count, Max, Q
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from goapp import go_rules
from goapp.models import (
    ChatMessage,
    GameResult,
    Room,
    RoomMessage,
    UserProfile,
)
from goapp.serializers import (
    ChatMessageSerializer,
    GameResultSerializer,
    PublicProfileSerializer,
    RegisterSerializer,
    RoomMessageSerializer,
    UserProfileSerializer,
)


# --- Аутентификация ----------------------------------------------------------
class RegisterView(generics.CreateAPIView):
    """POST /api/auth/register/ — регистрация нового пользователя."""

    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


# login/refresh реализованы готовыми вьюхами SimpleJWT (см. urls.py)


# --- Профиль -------------------------------------------------------------------
class ProfileView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/profile/ — просмотр и редактирование своего профиля."""

    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user.profile


class PublicProfileView(generics.RetrieveAPIView):
    """GET /api/profile/<id>/public/ — публичный профиль другого игрока."""

    queryset = UserProfile.objects.select_related('user')
    serializer_class = PublicProfileSerializer
    permission_classes = [AllowAny]


# --- Игровые сессии ------------------------------------------------------------
class GameResultViewSet(viewsets.ModelViewSet):
    """Сохранение игровых сессий текущего пользователя.

    POST /api/results/          — сохранить игру (состояние или результат)
    GET  /api/results/latest/   — загрузить последнее сохранение
    """

    serializer_class = GameResultSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # пользователь видит только свои сессии
        return GameResult.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['get'])
    def latest(self, request):
        """GET /api/results/latest/ — последнее сохранение пользователя."""
        result = self.get_queryset().order_by('-created_at').first()
        if result is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        return Response(self.get_serializer(result).data)


# --- Таблица лидеров -------------------------------------------------------------
class LeaderboardView(APIView):
    """GET /api/leaderboard/ — доступна гостям.

    Фильтры: ?level=easy|medium|hard, ?after=YYYY-MM-DD, ?before=YYYY-MM-DD.
    rank вычисляется при сортировке по score (desc).
    """

    permission_classes = [AllowAny]

    def get(self, request):
        # один игрок - одна строка: лучший результат, число партий,
        # дата последней завершённой партии
        qs = (
            GameResult.objects.filter(is_completed=True)
            .values('user__username')
            .annotate(
                best=Max('score'),
                games=Count('id'),
                last=Max('created_at'),
            )
            .order_by('-best', 'last')[:100]
        )
        data = [
            {
                'rank': rank,
                'username': row['user__username'],
                'score': row['best'],
                'games': row['games'],
                'date_achieved': row['last'],
            }
            for rank, row in enumerate(qs, start=1)
        ]
        return Response(data)


# --- Комнаты мультиплеера ---------------------------------------------------------
def _room_payload(room, user):
    """Полное состояние комнаты для опроса клиентами."""
    your_color = None
    if user.is_authenticated:
        if room.black_id == user.id:
            your_color = 'black'
        elif room.white_id == user.id:
            your_color = 'white'
    return {
        'code': room.code,
        'status': room.status,
        'black': room.black.username if room.black_id else None,
        'white': room.white.username if room.white_id else None,
        'you': your_color,
        **room.game_state,
    }


def _finish_room(room):
    """Завершает партию: считает итоговые очки (территория + пленные)
    и записывает результаты обоих игроков в таблицу лидеров."""
    gs = room.game_state
    # итоговые очки сохраняются в состоянии партии
    gs['scores'] = go_rules.final_scores(gs)
    room.status = 'finished'
    room.save()
    for user, key in ((room.black, 'b'), (room.white, 'w')):
        if user:
            GameResult.objects.create(
                user=user,
                game_state=gs,
                score=gs['scores'][key],
                level='easy',
                is_completed=True,
            )


class RoomViewSet(viewsets.GenericViewSet):
    """Комнаты: создание, список открытых, вход, ходы, пас, сдаться.

    POST /api/rooms/                  — создать (создатель = чёрные)
    GET  /api/rooms/?status=waiting   — список открытых комнат (лобби)
    GET  /api/rooms/<code>/           — состояние (можно смотреть гостям)
    POST /api/rooms/<code>/join/      — стать белыми и начать игру
    POST /api/rooms/<code>/move/      — ход {"i": 3, "j": 4}
    POST /api/rooms/<code>/pass/      — пас (два паса подряд = конец)
    POST /api/rooms/<code>/resign/    — сдаться
    """

    permission_classes = [AllowAny]

    def create(self, request):
        if not request.user.is_authenticated:
            return Response({'detail': 'Нужен вход в аккаунт'},
                            status=status.HTTP_401_UNAUTHORIZED)
        # короткий уникальный код комнаты
        while True:
            code = ''.join(
                secrets.choice(string.ascii_uppercase + string.digits)
                for _ in range(4)
            )
            if not Room.objects.filter(code=code).exists():
                break
        room = Room.objects.create(
            code=code,
            black=request.user,
            game_state=go_rules.create_game_state(),
        )
        return Response(_room_payload(room, request.user),
                        status=status.HTTP_201_CREATED)

    def list(self, request):
        """Лобби: открытые комнаты (жду соперника) + мои активные."""
        waiting = Room.objects.filter(status='waiting').select_related('black')
        mine = []
        if request.user.is_authenticated:
            mine = Room.objects.filter(
                status__in=['waiting', 'playing'],
            ).filter(Q(black=request.user) | Q(white=request.user))
        return Response({
            'waiting': [
                {'code': r.code, 'black': r.black.username} for r in waiting
            ],
            'mine': _room_payload(mine.first(), request.user)
            if mine else None,
        })

    def retrieve(self, request, pk=None):
        try:
            room = Room.objects.select_related('black', 'white').get(code=pk)
        except Room.DoesNotExist:
            return Response({'detail': 'Комната не найдена'},
                            status=status.HTTP_404_NOT_FOUND)
        return Response(_room_payload(room, request.user))

    @action(detail=True, methods=['post'])
    def join(self, request, pk=None):
        try:
            room = Room.objects.select_related('black', 'white').get(code=pk)
        except Room.DoesNotExist:
            return Response({'detail': 'Комната не найдена'},
                            status=status.HTTP_404_NOT_FOUND)
        if not request.user.is_authenticated:
            return Response({'detail': 'Нужен вход в аккаунт'},
                            status=status.HTTP_401_UNAUTHORIZED)
        if room.status != 'waiting':
            return Response({'detail': 'В комнате уже играют'},
                            status=status.HTTP_400_BAD_REQUEST)
        if room.black_id == request.user.id:
            return Response(_room_payload(room, request.user))
        room.white = request.user
        room.status = 'playing'
        room.save()
        return Response(_room_payload(room, request.user))

    @action(detail=True, methods=['post'])
    def move(self, request, pk=None):
        room = self._get_player_room(request, pk)
        if isinstance(room, Response):
            return room
        color = go_rules.BLACK if room.black_id == request.user.id \
            else go_rules.WHITE
        try:
            i, j = int(request.data['i']), int(request.data['j'])
            room.game_state = go_rules.place_stone(room.game_state, i, j, color)
        except (KeyError, TypeError, ValueError) as e:
            return Response({'detail': str(e)},
                            status=status.HTTP_400_BAD_REQUEST)
        room.save()
        return Response(_room_payload(room, request.user))

    @action(detail=True, methods=['post'])
    def pass_move(self, request, pk=None):
        """Пас. URL: POST /api/rooms/<code>/pass_move/"""
        room = self._get_player_room(request, pk)
        if isinstance(room, Response):
            return room
        color = go_rules.BLACK if room.black_id == request.user.id \
            else go_rules.WHITE
        try:
            room.game_state = go_rules.do_pass(room.game_state, color)
        except ValueError as e:
            return Response({'detail': str(e)},
                            status=status.HTTP_400_BAD_REQUEST)
        if room.game_state['finished']:
            _finish_room(room)
        else:
            room.save()
        return Response(_room_payload(room, request.user))

    @action(detail=True, methods=['post'])
    def resign(self, request, pk=None):
        room = self._get_player_room(request, pk)
        if isinstance(room, Response):
            return room
        room.game_state['finished'] = True
        _finish_room(room)
        return Response(_room_payload(room, request.user))

    @action(detail=True, methods=['get', 'post'])
    def chat(self, request, pk=None):
        """Локальный чат партии.

        GET  /api/rooms/<code>/chat/ - читать могут все (и гости),
        POST - только участники партии (чёрные/белые).
        """
        try:
            room = Room.objects.get(code=pk)
        except Room.DoesNotExist:
            return Response({'detail': 'Комната не найдена'},
                            status=status.HTTP_404_NOT_FOUND)

        if request.method == 'POST':
            if not request.user.is_authenticated:
                return Response({'detail': 'Нужен вход в аккаунт'},
                                status=status.HTTP_401_UNAUTHORIZED)
            if request.user.id not in (room.black_id, room.white_id):
                return Response(
                    {'detail': 'Писать в чат партии могут только её участники'},
                    status=status.HTTP_403_FORBIDDEN,
                )
            text = str(request.data.get('text', '')).strip()[:500]
            if not text:
                return Response({'detail': 'Пустое сообщение'},
                                status=status.HTTP_400_BAD_REQUEST)
            msg = RoomMessage.objects.create(room=room, user=request.user,
                                             text=text)
            return Response(RoomMessageSerializer(msg).data,
                            status=status.HTTP_201_CREATED)

        # GET: последние сообщения, ?after=<id> для инкрементальной догрузки
        from django.conf import settings
        qs = room.messages.select_related('user').order_by('-created_at')
        after = request.query_params.get('after')
        if after:
            qs = qs.filter(id__gt=after)
        limit = getattr(settings, 'CHAT_HISTORY_LIMIT', 500)
        return Response(RoomMessageSerializer(qs[:limit], many=True).data)

    def _get_player_room(self, request, code):
        """Возвращает комнату, если запрос идёт от её участника,
        иначе Response с ошибкой."""
        if not request.user.is_authenticated:
            return Response({'detail': 'Нужен вход в аккаунт'},
                            status=status.HTTP_401_UNAUTHORIZED)
        try:
            room = Room.objects.get(code=code)
        except Room.DoesNotExist:
            return Response({'detail': 'Комната не найдена'},
                            status=status.HTTP_404_NOT_FOUND)
        if request.user.id not in (room.black_id, room.white_id):
            return Response({'detail': 'Вы не участник этой комнаты'},
                            status=status.HTTP_403_FORBIDDEN)
        if room.status != 'playing':
            return Response({'detail': 'Игра не идёт'},
                            status=status.HTTP_400_BAD_REQUEST)
        return room


# --- Чат ------------------------------------------------------------------------
class ChatView(generics.ListCreateAPIView):
    """Общий чат: GET доступен всем (гости читают), POST — только
    авторизованным (гостю вернётся 401)."""

    serializer_class = ChatMessageSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated()]
        return [AllowAny()]

    def get_queryset(self):
        from django.conf import settings
        qs = ChatMessage.objects.select_related('user').order_by('-created_at')
        # ?after=<id> — инкрементальная подгрузка новых сообщений
        after = self.request.query_params.get('after')
        if after:
            qs = qs.filter(id__gt=after)
        # только последние CHAT_HISTORY_LIMIT сообщений (настраивается в settings)
        return qs[:getattr(settings, 'CHAT_HISTORY_LIMIT', 500)]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
