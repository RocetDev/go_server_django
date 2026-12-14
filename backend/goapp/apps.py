from django.apps import AppConfig


class GoappConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'goapp'

    def ready(self):
        # регистрируем сигнал auto-создания профиля
        from goapp import signals  # noqa: F401
