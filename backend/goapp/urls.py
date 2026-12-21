"""Список всех API-адресов: обычные path + роутер для viewset'ов."""
from django.urls import path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from goapp import views

router = DefaultRouter()
router.register('results', views.GameResultViewSet, basename='results')
# basename обязателен, т.к. RoomViewSet без queryset
router.register('rooms', views.RoomViewSet, basename='rooms')

urlpatterns = [
    # аутентификация (JWT-токены)
    path('auth/register/', views.RegisterView.as_view()),
    path('auth/login/', TokenObtainPairView.as_view()),
    path('auth/refresh/', TokenRefreshView.as_view()),
    # профиль
    path('profile/', views.ProfileView.as_view()),
    path('profile/<int:pk>/public/', views.PublicProfileView.as_view()),
    # таблица лидеров
    path('leaderboard/', views.LeaderboardView.as_view()),
    # чат
    path('chat/', views.ChatView.as_view()),
] + router.urls   # /api/results/... и /api/rooms/...
