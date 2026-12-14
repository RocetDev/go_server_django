from django.conf import settings
from django.contrib import admin
from django.http import FileResponse, HttpResponse
from django.urls import include, path
from django.urls import re_path


# SPA-старница: отдаём собранный Vue-фронтенд на корневом URL
def spa_index(request):
    index = settings.BASE_DIR / 'static' / 'index.html'
    if index.exists():
        return FileResponse(index.open('rb'))
    return HttpResponse(
        'Фронтенд не собран. Выполните: cd frontend && npm run build',
        status=404,
    )


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('goapp.urls')),
    re_path(r'^$', spa_index),
]
