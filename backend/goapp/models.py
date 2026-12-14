"""Модели данных игры "Го".

Все модели наследуются от абстрактной TimeStampedModel с полями
created_at / updated_at (требование задания).
"""
from django.contrib.auth.models import User
from django.db import models

from goapp import go_rules


class TimeStampedModel(models.Model):
    """Абстрактная базовая модель с временными метками."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class UserProfile(TimeStampedModel):
    """Расширенный профиль пользователя (доп. поля к стандартному User)."""

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='profile'
    )
    avatar = models.ImageField(upload_to='avatars/', blank=True)
    bio = models.TextField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True)

    def __str__(self):
        return f'Профиль {self.user.username}'


class GameResult(TimeStampedModel):
    """Игровая сессия / результат партии.

    game_state хранит полное состояние доски в JSON:
    {"board": [[0,1,2,...]], "turn": 1, "captures": {"b": 0, "w": 0},
     "passes": 0}
    Значения клетки: 0 - пусто, 1 - чёрный камень, 2 - белый.
    Отдельной таблицы Leaderboard нет: таблица лидеров строится
    сортировкой завершённых GameResult (rank вычисляется на лету).
    """

    LEVELS = [('easy', 'Лёгкий'), ('medium', 'Средний'), ('hard', 'Сложный')]

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='results'
    )
    game_state = models.JSONField(default=dict)
    score = models.IntegerField(default=0)
    level = models.CharField(max_length=10, choices=LEVELS, default='easy')
    time_played = models.IntegerField(default=0)  # секунды
    is_completed = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.user.username}: {self.score} ({self.level})'


class Room(TimeStampedModel):
    """Комната мультиплеера.

    Создатель комнаты играет чёрными, второй участник, зашедший в
    комнату, — белыми; после этого партия начинается. Ходы ходят
    через сервер (move/pass), состояние доски хранится в game_state.
    По завершении партии для обоих игроков создаются записи
    GameResult и они попадают в таблицу лидеров.
    """

    STATUSES = [
        ('waiting', 'Ожидание соперника'),
        ('playing', 'Идёт игра'),
        ('finished', 'Завершена'),
    ]

    code = models.CharField(max_length=6, unique=True)
    black = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='black_rooms',
        null=True, blank=True,
    )
    white = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='white_rooms',
        null=True, blank=True,
    )
    status = models.CharField(max_length=10, choices=STATUSES,
                              default='waiting')
    game_state = models.JSONField(default=go_rules.create_game_state)

    def __str__(self):
        return f'Комната {self.code} ({self.status})'


class RoomMessage(TimeStampedModel):
    """Сообщение локального чата партии (виден только внутри комнаты).

    Читать могут все (наблюдатели), писать - только участники партии
    (чёрные/белые), проверяется во вьюхе.
    """

    room = models.ForeignKey(
        Room, on_delete=models.CASCADE, related_name='messages'
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField(max_length=500)

    def __str__(self):
        return f'[{self.room.code}] {self.user.username}: {self.text[:30]}'


class ChatMessage(TimeStampedModel):
    """Сообщение общего чата.

    Читать могут все (в т.ч. гости), писать — только авторизованные
    (проверяется на уровне вьюхи). Модерация — удаление в админке.
    """

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='messages'
    )
    text = models.TextField(max_length=500)

    def __str__(self):
        return f'{self.user.username}: {self.text[:30]}'
