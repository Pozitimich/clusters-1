# services/desc.md

Прикладные сервисы: оркестрация домена, репозиториев и инфраструктуры.

## Файлы

- **session_service.py** — жизненный цикл сессии: `create_session` (с архивацией существующей), `load_session`, `save_session`, `start_game`. При загрузке собирает `Session` из `session.json` и `players.json`.
- **registration_service.py** — `register` (проверка регистрации, логина, буква, пароль, стартовое размещение, откат при `NoFreeStarAvailable`), `authenticate`.
- **start_placement_service.py** — `place_start`: спавн на свободной звезде (без объектов и владельца) или на резервной (по режиму `spawn_mode` или при отсутствии свободных), стартовый набор, сохранение карты и снапшота.
- **order_validation_service.py** — `validate`: ресурсный прогноз, проверка действий (включая `battle` с `target_login`), `available_actions`.
- **view_service.py** — `build_view`: `GameViewModel` для игрока — локации, здания, юниты (с `owner_login`), стройки, `rules` (включая `unit_power`/`building_power`), `draft`, `available_actions`. Владелец локации для окраски берётся по фактической верфи, а не по `Location.owner`.
- **turn_service.py** — `run_turn`/`try_auto_turn`: фазы `income → construction → unit_production → movement → battle → cleanup`; бой, пересчёт владельцев локаций, удаление игроков без верфи; автоход при сохранении всеми игроками.
- **scoring_service.py** — подсчёт очков с учётом готовых и строящихся объектов.
- **finish_game_service.py** — `finish`: очки, отчёт, статус `finished`.
- **archive_service.py** — `archive`: `archive/final_map.json`, статус `archived`.
- **__init__.py** — реэкспорт.
