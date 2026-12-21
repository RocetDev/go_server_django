"""Сериализаторы DRF: описывают, какие поля модели отдаём/принимаем."""
from django.contrib.auth.models import User
from rest_framework import serializers

from goapp.models import ChatMessage, GameResult, UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    """Свой профиль: чтение и редактирование."""

    username = serializers.CharField(source='user.username', read_only=True)
    # записываемое поле: файл можно загрузить через PATCH (multipart-form)
    avatar = serializers.ImageField(required=False)

    class Meta:
        model = UserProfile
        fields = ['id', 'username', 'avatar', 'bio', 'date_of_birth']
        read_only_fields = ['id', 'username']

    def to_representation(self, instance):
        """GET: avatar отдаём полным URL (http://<хост>:8000/media/...).

        Фронтенд и backend — разные контейнеры, браузер грузит картинки
        напрямую с backend, поэтому относительного '/media/...' мало —
        нужен абсолютный адрес, собранный из запроса к API.
        """
        data = super().to_representation(instance)
        request = self.context.get('request')
        if data.get('avatar') and request is not None:
            data['avatar'] = request.build_absolute_uri(instance.avatar.url)
        return data


class PublicProfileSerializer(serializers.ModelSerializer):
    """Публичный профиль другого игрока: минимум полей."""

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
        # create_user сохраняет пароль в виде хеша
        return User.objects.create_user(**validated_data)


class GameResultSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = GameResult
        fields = ['id', 'username', 'game_state', 'score', 'level',
                  'time_played', 'is_completed', 'created_at']
        read_only_fields = ['id', 'username', 'created_at']


class ChatMessageSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = ChatMessage
        fields = ['id', 'username', 'text', 'created_at']
        read_only_fields = ['id', 'username', 'created_at']
