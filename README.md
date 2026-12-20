# Cosmic Clusters

Абстрактная пошаговая мультиплеерная космическая стратегия. Игроки развивают свои Кластеры в едином космическом пространстве: строят здания, добывают ресурсы, производят и перемещают юнитов, воюют и захватывают локации.

Игра идёт по сессиям; условия завершения каждой сессии могут быть разными. В планах — приоритет на кооперацию, асимметрию игроков, активное участие гейм-мастера и мировые ивенты.

## Документация

- [`Механики.md`](Механики.md) — как игра работает с точки зрения игрока и администратора, а также планы по игровому контенту.
- [`Теги.md`](Теги.md) — справочник по тегам поведения и полям конфига.
- [`Управление сессией.md`](<Управление сессией.md>) — памятка по командам администрирования.
- `game/desc.md` — структура проекта, запуск, данные сессии.
- `domain/desc.md`, `infrastructure/desc.md`, `services/desc.md`, `rendering/desc.md`, `api/desc.md`, `scripts/desc.md`, `tests/desc.md` — описания папок.
- `infrastructure/repositories/desc.md`, `tests/*/desc.md` — описания вложенных папок.

## Быстрый старт

```bash
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows

pip install -r requirements.txt

uvicorn api.app:app --reload --port 8000
```

Создать сессию и зарегистрировать игрока:

```bash
python -m scripts.admin create-session --id s1 --width 20 --height 20 \
    --locations 30 --star 0.3 --asteroid 0.4 --crystal 0.3 \
    --min-distance 0.6 --seed 42

python -m scripts.admin register s1 alice pw
```

Открыть в браузере:

```text
http://127.0.0.1:8000/login
```

Ввести `s1` / `alice` / `pw` — откроется `/game/s1`.

## Требования

- Python 3.11+ (используются `int | None`, `from __future__ import annotations`).
- Зависимости — в `requirements.txt`: FastAPI, uvicorn, pydantic, pytest, httpx, ruff.

## Структура проекта

```text
game/
  domain/                 # модели, правила, генерация карты, бой
  infrastructure/         # файлы, репозитории, сериализация, конфиг
  services/               # сессии, регистрация, ход, очки, архив
  rendering/              # HTML/SVG
  api/                    # FastAPI
  scripts/                # CLI-администрирование
  static/                 # клиентские JS-модули
  tests/                  # pytest
  sessions/               # данные сессий (создаётся во время работы)
```

Слои и зависимости: `api → services → domain`, `api → rendering`, `services → infrastructure → domain`. Домен не знает о FastAPI, файлах и рендеринге.

## Переменные окружения

- `COSMIC_SESSIONS_ROOT` — директория сессий (по умолчанию `./sessions`).
- `COSMIC_SECRET` — секрет подписи cookie (если не задан, генерируется при старте).
- `COSMIC_ADMIN_TOKEN` — токен админа для `X-Admin-Token` (по умолчанию `admin`).
- `COSMIC_STATIC_DIR` — директория статики (по умолчанию `./static`).

## Тесты

```bash
pytest
```

## Администрирование

Полный список команд — в [`commands.md`](commands.md). Кратко: создание сессии, регистрация игроков, запуск/завершение/архивирование, ходы, логи, удаление игрока, переключение режима спавна. Доступны как CLI (`scripts/admin.py`), так и HTTP-эндпоинты `/admin/...`.