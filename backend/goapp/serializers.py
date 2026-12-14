"""Сериализаторы DRF."""
from django.contrib.auth.models import User
from rest_framework import serializers

from goapp.models import ChatMessage, GameResult, RoomMessage, UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    """Профиль: свои данные — чтение и редактирование."""

    username = serializers.CharField(source='user.username', read_only=True)

    def get_avatar(self, obj):
        """Относительный путь к аватару (/media/...).

        Абсолютный URL (с host из запроса) ломает картинку, когда сайт
        открывают не с localhost, а по IP из локальной сети: браузер
        искал бы файл на 'localhost' и показывал битую ссылку.
        """
        if not obj.avatar:
            return None
        url = obj.avatar.url
        # гарантируем ведущий слэш: '/media/...' (работает с любого хоста)
        return url if url.startswith('/') else '/' + url

    avatar = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = ['id', 'username', 'avatar', 'bio', 'date_of_birth']
        read_only_fields = ['id', 'username']


class PublicProfileSerializer(serializers.ModelSerializer):
    """Публичный профиль другого игрока: без лишних данных, только юзер."""

    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = UserProfile
        fields = ['id', 'username', 'avatar', 'bio']


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ['username', 'password']

    def create(self, validated_data):
        # set_password сохраняет пароль в виде хеша (PBKDF2)
        return User.objects.create_user(
            username=validated_data['username'],
            password=validated_data['password'],
        )


class GameResultSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = GameResult
        fields = [
            'id', 'username', 'game_state', 'score', 'level',
            'time_played', 'is_completed', 'created_at',
        ]
        read_only_fields = ['id', 'username', 'created_at']


class ChatMessageSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = ChatMessage
        fields = ['id', 'username', 'text', 'created_at']
        read_only_fields = ['id', 'username', 'created_at']


class RoomMessageSerializer(serializers.ModelSerializer):
    """Сообщение локального чата партии."""

    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = RoomMessage
        fields = ['id', 'username', 'text', 'created_at']
        read_only_fields = ['id', 'username', 'created_at']
