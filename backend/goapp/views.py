import secrets
import string

from django.conf import settings
from django.contrib.auth.models import User
from django.db.models import Count, Max, Q
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from goapp import go_rules
from goapp.models import ChatMessage, GameResult, Room, UserProfile
from goapp.serializers import (
    ChatMessageSerializer,
    GameResultSerializer,
    PublicProfileSerializer,
    RegisterSerializer,
    UserProfileSerializer,
)


def bad(detail, code):
    """Короткая запись для ответа с ошибкой: bad('Игра не идёт', 400)."""
    return Response({'detail': detail}, status=code)


# --- Аутентификация ----------------------------------------------------------

class RegisterView(generics.CreateAPIView):
    """POST /api/auth/register/ — регистрация (логин/refresh — SimpleJWT)."""

    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


# --- Профиль -------------------------------------------------------------------

class ProfileView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/profile/ — посмотреть и отредактировать свой профиль."""

    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user.profile  # профиль всегда только свой


class PublicProfileView(generics.RetrieveAPIView):
    """GET /api/profile/<id>/public/ — публичный профиль другого игрока."""

    queryset = UserProfile.objects.select_related('user')
    serializer_class = PublicProfileSerializer
    permission_classes = [AllowAny]


# --- Сохранение игры -------------------------------------------------------------

class GameResultViewSet(viewsets.ModelViewSet):
    """Сохранение игровых сессий текущего пользователя.

    POST /api/results/          — сохранить игру
    GET  /api/results/latest/   — загрузить последнее сохранение
    """

    serializer_class = GameResultSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # пользователь видит только свои сессии
        return GameResult.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)  # автор — из запроса

    @action(detail=False, methods=['get'])
    def latest(self, request):
        """GET /api/results/latest/ — последнее сохранение."""
        result = self.get_queryset().order_by('-created_at').first()
        if result is None:
            return bad('Сохранений нет', status.HTTP_404_NOT_FOUND)
        return Response(self.get_serializer(result).data)


# --- Таблица лидеров -------------------------------------------------------------

class LeaderboardView(APIView):
    """GET /api/leaderboard/?level=easy&after=2024-01-01&before=2025-01-01

    Доступна гостям. Одна строка на игрока: лучший результат, число
    партий, дата последней завершённой партии. rank — по порядку.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        qs = GameResult.objects.filter(is_completed=True)
        # if request.query_params.get('level'):
        #     qs = qs.filter(level=request.query_params['level'])
        if request.query_params.get('after'):
            qs = qs.filter(created_at__date__gte=request.query_params['after'])
        if request.query_params.get('before'):
            qs = qs.filter(created_at__date__lte=request.query_params['before'])

        rows = (qs.values('user__username')
                .annotate(best=Max('score'), games=Count('id'), last=Max('created_at'))
                .order_by('-best', 'last')[:100])
        data = [
            {'rank': n, 'username': r['user__username'], 'score': r['best'],
             'games': r['games'], 'date_achieved': r['last']}
            for n, r in enumerate(rows, start=1)
        ]
        return Response(data)


# --- Комнаты мультиплеера ---------------------------------------------------------

def room_payload(room, user):
    """Полное состояние комнаты (то, что видит клиент)."""
    color = None
    if user.is_authenticated:
        if room.black_id == user.id:
            color = 'black'
        elif room.white_id == user.id:
            color = 'white'
    return {
        'code': room.code,
        'status': room.status,
        'black': room.black.username if room.black_id else None,
        'white': room.white.username if room.white_id else None,
        'you': color,
        **room.game_state,
    }


def get_room(code):
    """Комната по коду или None."""
    return Room.objects.filter(code=code).select_related('black', 'white').first()


def get_player_room(request, code):
    """Комната для хода/паса/сдачи: (комната, None) либо (None, ответ-ошибка)."""
    if not request.user.is_authenticated:
        return None, bad('Нужен вход в аккаунт', status.HTTP_401_UNAUTHORIZED)
    room = get_room(code)
    if room is None:
        return None, bad('Комната не найдена', status.HTTP_404_NOT_FOUND)
    if request.user.id not in (room.black_id, room.white_id):
        return None, bad('Вы не участник этой комнаты', status.HTTP_403_FORBIDDEN)
    if room.status != 'playing':
        return None, bad('Игра не идёт', status.HTTP_400_BAD_REQUEST)
    return room, None


def finish_room(room):
    """Конец партии: считаем очки (территория + пленные) и сохраняем
    результат обоих игроков — они попадают в таблицу лидеров."""
    room.game_state['scores'] = go_rules.final_scores(room.game_state)
    room.status = 'finished'
    room.save()
    for user, key in ((room.black, 'b'), (room.white, 'w')):
        if user:
            GameResult.objects.create(user=user, game_state=room.game_state,
                                      score=room.game_state['scores'][key],
                                      level='easy', is_completed=True)


class RoomViewSet(viewsets.GenericViewSet):
    """Комнаты: создание, лобби, вход, ходы, пас, сдача.

    POST /api/rooms/                  — создать (создатель = чёрные)
    GET  /api/rooms/                  — лобби: открытые комнаты + моя
    GET  /api/rooms/<code>/           — состояние (можно смотреть гостям)
    POST /api/rooms/<code>/join/      — войти вторым (белые) и начать игру
    POST /api/rooms/<code>/move/      — ход {"i": 3, "j": 4}
    POST /api/rooms/<code>/pass_move/ — пас (два паса подряд = конец)
    POST /api/rooms/<code>/resign/    — сдаться
    """

    permission_classes = [AllowAny]

    def create(self, request):
        if not request.user.is_authenticated:
            return bad('Нужен вход в аккаунт', status.HTTP_401_UNAUTHORIZED)
        # короткий случайный код комнаты, например "K7F2"
        while True:
            code = ''.join(secrets.choice(string.ascii_uppercase + string.digits)
                           for _ in range(4))
            if not Room.objects.filter(code=code).exists():
                break
        room = Room.objects.create(code=code, black=request.user,
                                   game_state=go_rules.create_game_state())
        return Response(room_payload(room, request.user),
                        status=status.HTTP_201_CREATED)

    def list(self, request):
        waiting = Room.objects.filter(status='waiting').select_related('black')
        mine = None
        if request.user.is_authenticated:
            mine = (Room.objects.filter(status__in=['waiting', 'playing'])
                    .filter(Q(black=request.user) | Q(white=request.user))).first()
        return Response({
            'waiting': [{'code': r.code, 'black': r.black.username} for r in waiting],
            'mine': room_payload(mine, request.user) if mine else None,
        })

    def retrieve(self, request, pk=None):
        room = get_room(pk)
        if room is None:
            return bad('Комната не найдена', status.HTTP_404_NOT_FOUND)
        return Response(room_payload(room, request.user))

    @action(detail=True, methods=['post'])
    def join(self, request, pk=None):
        if not request.user.is_authenticated:
            return bad('Нужен вход в аккаунт', status.HTTP_401_UNAUTHORIZED)
        room = get_room(pk)
        if room is None:
            return bad('Комната не найдена', status.HTTP_404_NOT_FOUND)
        if room.status != 'waiting':
            return bad('В комнате уже играют', status.HTTP_400_BAD_REQUEST)
        if room.black_id != request.user.id:
            room.white = request.user
            room.status = 'playing'
            room.save()
        return Response(room_payload(room, request.user))

    @action(detail=True, methods=['post'])
    def move(self, request, pk=None):
        room, error = get_player_room(request, pk)
        if error:
            return error
        color = go_rules.BLACK if room.black_id == request.user.id else go_rules.WHITE
        try:
            i, j = int(request.data['i']), int(request.data['j'])
            room.game_state = go_rules.place_stone(room.game_state, i, j, color)
        except (KeyError, TypeError, ValueError) as e:
            return bad(str(e), status.HTTP_400_BAD_REQUEST)
        room.save()
        return Response(room_payload(room, request.user))

    @action(detail=True, methods=['post'])
    def pass_move(self, request, pk=None):
        room, error = get_player_room(request, pk)
        if error:
            return error
        color = go_rules.BLACK if room.black_id == request.user.id else go_rules.WHITE
        try:
            room.game_state = go_rules.do_pass(room.game_state, color)
        except ValueError as e:
            return bad(str(e), status.HTTP_400_BAD_REQUEST)
        if room.game_state['finished']:
            finish_room(room)
        else:
            room.save()
        return Response(room_payload(room, request.user))

    @action(detail=True, methods=['post'])
    def resign(self, request, pk=None):
        room, error = get_player_room(request, pk)
        if error:
            return error
        room.game_state['finished'] = True
        finish_room(room)
        return Response(room_payload(room, request.user))


# --- Чат ------------------------------------------------------------------------

class ChatView(generics.ListCreateAPIView):
    """Общий чат: GET — читать могут все (даже гости), POST — только
    авторизованные (гостю вернётся 401)."""

    serializer_class = ChatMessageSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated()]
        return [AllowAny()]

    def get_queryset(self):
        qs = ChatMessage.objects.select_related('user').order_by('-created_at')
        # ?after=<id> — подгрузить только новые сообщения
        after = self.request.query_params.get('after')
        if after:
            qs = qs.filter(id__gt=after)
        limit = getattr(settings, 'CHAT_HISTORY_LIMIT', 500)
        return qs[:limit]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
