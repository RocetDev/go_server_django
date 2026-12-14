"""API-вьюхи игры "Го".

Уровни доступа:
  - гость (AllowAny):        GET /api/leaderboard/, GET /api/chat/,
                             GET /api/profile/<id>/public/
  - авторизованный (JWT):    профиль, сохранение/загрузка игры, POST чата
  - администратор:           всё через /admin/
"""
from django.contrib.auth.models import User
from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from goapp.models import ChatMessage, GameResult, UserProfile
from goapp.serializers import (
    ChatMessageSerializer,
    GameResultSerializer,
    PublicProfileSerializer,
    RegisterSerializer,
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
        qs = GameResult.objects.filter(is_completed=True).select_related('user')

        level = request.query_params.get('level')
        if level:
            qs = qs.filter(level=level)
        date_after = request.query_params.get('after')
        if date_after:
            qs = qs.filter(created_at__date__gte=date_after)
        date_before = request.query_params.get('before')
        if date_before:
            qs = qs.filter(created_at__date__lte=date_before)

        qs = qs.order_by('-score', 'created_at')[:100]
        data = []
        for rank, r in enumerate(qs, start=1):
            data.append({
                'rank': rank,
                'username': r.user.username,
                'score': r.score,
                'level': r.level,
                'date_achieved': r.created_at,
            })
        return Response(data)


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
        qs = ChatMessage.objects.select_related('user').order_by('-created_at')
        # ?after=<id> — инкрементальная подгрузка новых сообщений
        after = self.request.query_params.get('after')
        if after:
            qs = qs.filter(id__gt=after)
        return qs[:100]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
