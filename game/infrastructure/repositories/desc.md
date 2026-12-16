# infrastructure/repositories/desc.md

JSON-репозитории для файлов сессии.

## Файлы

- **base.py** — `JsonFileRepository`.
- **session_repo.py** — `session.json` (id, статус, ход, `used_letters`, `registration_open`; без игроков).
- **config_repo.py** — `config.json` (`SessionConfig`).
- **players_repo.py** — `players.json` (единственный источник истины по игрокам).
- **map_repo.py** — `map.json` (`GameMap`, включая `reserve`).
- **state_repo.py** — снапшоты `state/turn_NNN.json`.
- **orders_repo.py** — черновики `orders/turn_NNN/player_X.json`.
- **log_repo.py** — логи `logs/turn_NNN.log.jsonl`.
- **report_repo.py** — `reports/final_scores.json`.
- **archive_repo.py** — `archive/final_map.json`.
- **__init__.py** — реэкспорт.
