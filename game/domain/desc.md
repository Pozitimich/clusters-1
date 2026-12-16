# domain/desc.md

Ядро игры: модели, правила, генерация карты, доменные ошибки. Не зависит от FastAPI, JSON-хранилища и рендеринга.

## Файлы

- **models.py** — доменные модели: `Session`, `Player`, `GameMap` (с `reserve_locations`), `Location` и наследники (`Star`, `AsteroidField`, `CrystalField`), `Building`, `Unit`, `ConstructionSite`, `Action` и варианты (`BuildBuildingAction`, `ProduceUnitAction`, `MoveUnitAction`, `CancelConstructionAction`, `BattleAction` с `target_login`), `OrderDraft`, `TurnSnapshot`, `GameLogEntry`, `ScoreReport`. У `Session` есть `registration_open`; у `Player` — `pending_spawn`.
- **game_rules.py** — `GameRules` (стоимости, время стройки, `SCOUT_RANGE`, порядок фаз с `battle`, веса очков, алфавит букв, палитра `PLAYER_COLORS`, стартовый набор `START_LOADOUT`, доход добытчика 2 ресурса, доход верфи +1/+1, `UNIT_POWER`, `BUILDING_POWER`), `SessionConfig` (включая `spawn_mode`), `player_color_for_letter`.
- **errors.py** — доменные исключения: `DomainError`, `InvalidSessionConfig`, `MapGenerationError`, `StorageError`, `SessionNotFound`, `RegistrationClosed`, `LoginAlreadyTaken`, `NoFreeLetterAvailable`, `NoFreeStarAvailable`, `SessionAlreadyStarted`, `InvalidCredentials`, `SessionFinished`, `SessionNotFinished`, `SessionAlreadyArchived`.
- **letter_allocator.py** — `PlayerLetterAllocator`: выдача букв `A..Z`, затем `a..z`.
- **poisson_disk.py** — Poisson disk sampling по Бридсону.
- **map_generator.py** — генерация карты: валидация конфига, точки из `poisson_disk`, отбор `target_location_count`, остаток — в `reserve_locations` (звёзды резерва), назначение типов по долям, id `star_001` / `ast_001` / `cry_001`, резерв `reserve_001`.
- **resource_ledger.py** — `ResourceProjection` и `project_resources`; доход от существующих добытчиков (+2) и верфи (+1/+1), списание стоимости действий.
- **validation_rules.py** — `ActionValidation`, `side_power`, `power_against`, `owners_on_location`, проверки стройки (нет чужих зданий, есть свой объект, своя сила ≥ вражеской), производства (своя верфь, не занята), перемещения (радиус, одно на юнит), отмены (только текущий ход), боя (свои юниты, чужие объекты или нейтральные здания, сила, выбор цели при нескольких противниках, ничья без чужих юнитов не бой).
- **battle.py** — `BattleResult`, `resolve_battle`: победа/поражение/ничья, потери по формуле `x = сила_проигравшего // 2`, сортировка юнитов по `SCORE_WEIGHTS`, переход зданий (включая нейтральные) победителю.
- **actions.py** — `ActionDescriptor` для меню доступных действий.
