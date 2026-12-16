# api/desc.md

Слой FastAPI: контроллеры, зависимости, безопасность, ошибки.

## Файлы

- **app.py** — `create_app(config)`: сервисы в `app.state`, роутеры, обработчик доменных ошибок, статика.
- **deps.py** — зависимости FastAPI.
- **security.py** — подпись/проверка токена (HMAC-SHA256), `require_auth` (cookie), `require_admin` (`X-Admin-Token`).
- **errors.py** — единый JSON ошибок.
- **auth.py** — `POST /auth/login`, `POST /auth/logout`.
- **register.py** — `POST /register`.
- **game.py** — `GET /game/{id}` (HTML, редирект на `/login` без авторизации), `GET /game/{id}/view`, `GET/POST /game/{id}/draft` (с `target_login` для боя, автоход через `try_auto_turn`).
- **admin.py** — `POST /admin/sessions`, `start`, `turn`, `finish`, `archive`, `GET logs`, `POST /players/{login}/remove` (с пересчётом владельцев локаций), `POST /spawn-mode`.
- **login_page.py** — `GET /login` (HTML-форма; если сессия одна — поле `session_id` заполняется автоматически).
