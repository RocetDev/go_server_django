# Браузерная игра «Го»

Серверное веб-приложение на **Django + Django REST Framework** (backend API +
админ-панель) и **Vue 3** (frontend, собирается через Vite). Игра — упрощённое
«Го» на доске 9×9: захват камней без свободий, два паса завершают партию.

## Возможности

- Регистрация и вход по JWT-токенам (`/api/auth/...`).
- Три уровня доступа:
  - **гость** — таблица лидеров, чтение общего чата, публичные профили;
  - **авторизованный** — сохранение/загрузка игры, редактирование профиля,
    запись в чат, попадание в рейтинг;
  - **администратор** — Django Admin: модерация чата, XLSX-отчёты.
- Сохранение игрового состояния в JSON (`game_state`), загрузка последнего
  сохранения, результаты завершённых партий попадают в таблицу лидеров.
- Таблица лидеров с фильтрами по уровню сложности и дате.
- Общий чат: чтение — всем, запись — только авторизованным.
- Админка: выгрузка игровых сессий в XLSX **с выбором полей**, модерация чата,
  управление пользователями и сброс паролей.

## Запуск в Docker

```bash
docker compose up --build
```

- Frontend: http://localhost:8080
- Админка: http://localhost:8080/admin/

## Запуск без Docker (для разработки)

Нужен Python 3.12+ (и `uv`, либо любой venv) и Node.js 20+.

```bash
# backend
uv sync
uv run python backend/manage.py migrate
# собранный фронтенд уже в backend/static; если меняли код Vue:
cd frontend && npm install && npm run build && cd ..
uv run python backend/manage.py runserver
```

Открыть http://localhost:8000 — Django отдаёт и API, и собранный фронтенд.

## Структура

```
backend/          Django: config/ (настройки), goapp/ (модели, API, админка)
frontend/         Vue 3 + Vite: экраны игры, лидеров, профиля, чата
docker-compose.yml  PostgreSQL + backend + frontend(nginx)
```

## Модели данных

- `TimeStampedModel` — абстрактная база (`created_at`, `updated_at`),
- `UserProfile` — профиль (avatar, bio, date_of_birth),
- `GameResult` — игровая сессия (game_state JSON, score, level, time_played,
  is_completed); таблица лидеров строится из завершённых сессий,
- `ChatMessage` — сообщения общего чата.
