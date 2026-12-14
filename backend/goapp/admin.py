"""Админ-панель: управление пользователями, сессиями, чатом + XLSX-отчёт."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import path
from openpyxl import Workbook
from openpyxl.styles import Font

from goapp.models import ChatMessage, GameResult, UserProfile

# Поля GameResult, доступные для выгрузки в XLSX
EXPORT_FIELDS = [
    ('id', 'ID сессии'),
    ('user', 'Игрок'),
    ('level', 'Уровень'),
    ('score', 'Очки'),
    ('time_played', 'Время (сек)'),
    ('is_completed', 'Завершена'),
    ('created_at', 'Дата'),
]


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'date_of_birth']
    search_fields = ['user__username']


# User уже зарегистрирован по умолчанию — снимаем и регистрируем свой вариант
admin.site.unregister(User)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """Пользователи + инлайн-профиль: здесь же выдаются вручную
    правки профиля и выполняется сброс пароля (штатный механизм)."""

    inlines = [UserProfileInline]


@admin.register(GameResult)
class GameResultAdmin(admin.ModelAdmin):
    list_display = ['user', 'score', 'level', 'time_played', 'is_completed',
                    'created_at']
    list_filter = ['level', 'is_completed', 'created_at']
    search_fields = ['user__username']
    actions = ['export_xlsx']

    @admin.action(description='Экспортировать в XLSX (с выбором полей)')
    def export_xlsx(self, request, queryset):
        """Шаг 1 экспорта: переход на форму выбора полей с id сессий."""
        ids = ','.join(str(pk) for pk in queryset.values_list('id', flat=True))
        return redirect(f'export-xlsx/?ids={ids}')

    def get_urls(self):
        urls = super().get_urls()
        # кастомная страница админки: форма выбора полей + генерация файла
        custom = [
            path(
                'export-xlsx/',
                self.admin_site.admin_view(self.export_xlsx_view),
                name='gameresult_export_xlsx',
            ),
        ]
        return custom + urls

    def export_xlsx_view(self, request):
        ids_raw = request.GET.get('ids') or request.POST.get('ids', '')

        if request.method == 'POST':
            # выбранные пользователем поля
            fields = request.POST.getlist('fields') or ['id', 'user', 'score']
            qs = GameResult.objects.filter(
                id__in=[int(i) for i in ids_raw.split(',') if i]
            ).select_related('user')

            wb = Workbook()
            ws = wb.active
            ws.title = 'Отчёт по сессиям'

            labels = dict(EXPORT_FIELDS)
            ws.append([labels.get(f, f) for f in fields])
            for cell in ws[1]:
                cell.font = Font(bold=True)

            for r in qs:
                row = []
                for f in fields:
                    if f == 'user':
                        row.append(r.user.username)
                    else:
                        row.append(getattr(r, f))
                ws.append(row)

            response = HttpResponse(
                content_type=(
                    'application/vnd.openxmlformats-officedocument'
                    '.spreadsheetml.sheet'
                ),
            )
            response['Content-Disposition'] = (
                'attachment; filename=game_results_report.xlsx'
            )
            wb.save(response)
            return response

        # GET: показать форму с чекбоксами полей
        return render(
            request,
            'admin/export_xlsx_form.html',
            {'ids': ids_raw, 'fields': EXPORT_FIELDS},
        )


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    """Модерация чата: поиск, фильтр и удаление сообщений."""

    list_display = ['user', 'text', 'created_at']
    search_fields = ['user__username', 'text']
    list_filter = ['created_at']
