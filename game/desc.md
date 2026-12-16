# game/desc.md

Корень проекта Cosmic Clusters (преальфа-1).

## Структура

```text
game/
  domain/                 # ядро: модели, правила, генерация карты, бой
  infrastructure/         # файлы, репозитории, сериализация, конфиг
    repositories/
  services/               # сессии, регистрация, ход, очки, архив
  rendering/              # HTML/SVG
  api/                    # FastAPI
  scripts/                # CLI-администрирование
  static/                 # клиентские JS-модули
  tests/
    domain/
    infrastructure/
    services/
    api/
  sessions/               # данные сессий (создаётся во время работы)
  requirements.txt
  pytest.ini
```

## Запуск

```bash
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows
pip install -r requirements.txt
uvicorn api.app:app --reload --port 8000
```

## Переменные окружения

- `COSMIC_SESSIONS_ROOT` — директория сессий (по умолчанию `./sessions`).
- `COSMIC_SECRET` — секрет подписи cookie.
- `COSMIC_ADMIN_TOKEN` — токен админа (`X-Admin-Token`, по умолчанию `admin`).
- `COSMIC_STATIC_DIR` — директория статики (по умолчанию `./static`).

## Тесты

```bash
pytest
```

## Данные сессии

```text
sessions/{session_id}/
  session.json
  config.json
  players.json
  map.json                  # локации + reserve
  state/turn_NNN.json       # здания, юниты, стройки
  orders/turn_NNN/player_X.json
  logs/turn_NNN.log.jsonl
  reports/final_scores.json
  archive/final_map.json
  .lock
```

## md-описания по папкам

- `domain/desc.md`
- `infrastructure/desc.md`
- `infrastructure/repositories/desc.md`
- `services/desc.md`
- `rendering/desc.md`
- `api/desc.md`
- `scripts/desc.md`
- `tests/desc.md`
- `tests/domain/desc.md`
- `tests/infrastructure/desc.md`
- `tests/services/desc.md`
- `tests/api/desc.md`
