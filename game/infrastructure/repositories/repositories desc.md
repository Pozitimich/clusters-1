# infrastructure/repositories/

JSON-репозитории для файлов сессии. Каждый репозиторий отвечает за один тип файла и работает с «сырыми» dict'ами; сериализация моделей — отдельный слой.

## Файлы

- **base.py** — `JsonFileRepository` — базовая обёртка над JSON-файлом: `exists`, `load_raw`, `save_raw` (через `atomic_write_json`).
- **session_repo.py** — `SessionRepository` — `session.json` (id, статус, ход, игроки).
- **config_repo.py** — `ConfigRepository` — `config.json` (`SessionConfig`).
- **players_repo.py** — `PlayersRepository` — `players.json` (словарь `login -> Player`).
- **map_repo.py** — `MapRepository` — `map.json` (`GameMap`).
- **state_repo.py** — `StateRepository` — снапшоты состояния по ходам: `state/turn_NNN.json`; методы `save_snapshot`, `load_snapshot`, `list_snapshots`.
- **orders_repo.py** — `OrdersRepository` — черновики приказов: `orders/turn_NNN/player_X.json`; методы `save_draft`, `load_draft`, `list_drafts`.
- **log_repo.py** — `LogRepository` — логи хода: `logs/turn_NNN.log.jsonl`; методы `append`, `load`.
- **report_repo.py** — `ReportRepository` — `reports/final_scores.json`.
- **archive_repo.py** — `ArchiveRepository` — `archive/final_map.json`.
- **__init__.py** — реэкспорт всех репозиториев.