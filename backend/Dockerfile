# --- Этап 1: сборка Vue-фронтенда -------------------------------------------
# Собранные ассеты пишутся в /static_out и копируются в образ backend'а,
# откуда их раздаёт Django через whitenoise (nginx не используется).
FROM node:20-alpine AS frontend-build
WORKDIR /src
COPY frontend/package*.json ./
RUN npm ci || npm install
COPY frontend/ .
RUN VITE_OUT_DIR=/static_out VITE_BASE=/static/ npm run build

# --- Этап 2: Django backend ---------------------------------------------------
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .
COPY --from=frontend-build /static_out ./static

EXPOSE 8000

# при старте: миграции -> сбор статики -> gunicorn
CMD ["sh", "-c", "python manage.py migrate && python manage.py collectstatic --noinput && gunicorn -b 0.0.0.0:8000 config.wsgi:application"]
