from django.urls import path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from goapp import views

router = DefaultRouter()
router.register('results', views.GameResultViewSet, basename='results')
# комнаты: basename обязателен, т.к. ViewSet без queryset
router.register('rooms', views.RoomViewSet, basename='rooms')

urlpatterns = [
    # аутентификация (JWT)
    path('auth/register/', views.RegisterView.as_view()),
    path('auth/login/', TokenObtainPairView.as_view()),
    path('auth/refresh/', TokenRefreshView.as_view()),
    # профиль
    path('profile/', views.ProfileView.as_view()),
    path('profile/<int:pk>/public/', views.PublicProfileView.as_view()),
    # лидерборд
    path('leaderboard/', views.LeaderboardView.as_view()),
    # чат
    path('chat/', views.ChatView.as_view()),
] + router.urls
