# Архитектура Cosmic Clusters

Документ описывает слои, зависимости и структуру проекта. Правила игры с точки
зрения игрока — в `Механики.md`, история обновлений — в `changelog/`.

## Слои и зависимости

api → services → domain
api → rendering
services → infrastructure → domain

- **domain** — ядро: модели, правила, генерация карты, бой, логистика, валидация.
  Не знает о FastAPI, файлах, рендеринге, сериализации.
- **infrastructure** — файловая система, блокировки, атомарная запись, пароли,
  сериализация, конфиг, JSON-репозитории.
- **services** — оркестрация: сессии, регистрация, стартовое размещение, ход,
  валидация черновиков, view-модель, очки, завершение, архив.
- **rendering** — серверный рендеринг: `GameViewModel` → HTML/SVG.
- **api** — FastAPI: контроллеры, зависимости, безопасность, ошибки.
- **scripts** — CLI-администрирование (те же сервисы, что и в API).
- **static** — клиентские ES-модули (vanilla JS).
- **tests** — pytest, структура зеркалит слои.

## Структура

game/
  domain/                 # модели, правила, генерация карты, бой, логистика
  infrastructure/         # файлы, репозитории, сериализация, конфиг
    repositories/
  services/               # сессии, регистрация, ход, очки, архив, view
  rendering/              # HTML/SVG
  api/                    # FastAPI
  scripts/                # CLI-администрирование
  static/                 # клиентские JS-модули
  tests/                  # pytest
  sessions/               # данные сессий (создаётся во время работы)
  requirements.txt
  pytest.ini

## domain/

Ядро игры. Не зависит от FastAPI, JSON-хранилища и рендеринга.

- **models.py** — доменные модели: `Session`, `Player`, `GameMap` (с
  `reserve_locations`), `Location` и наследники (`Star`, `AsteroidField`,
  `CrystalField`), `Building`, `Unit` (с `route` для долгосрочного
  перемещения), `ConstructionSite`, действия (`BuildBuildingAction`,
  `ProduceUnitAction`, `MoveUnitAction`, `CancelConstructionAction`,
  `BattleAction` с `target_login`), `OrderDraft`, `TurnSnapshot`,
  `GameLogEntry`, `ScoreReport`. У `Session` — `registration_open`; у
  `Player` — `pending_spawn`.
- **game_rules.py** — `GameRules` (стоимости, время стройки, `SCOUT_RANGE`,
  порядок фаз, веса очков, алфавит букв, палитра `PLAYER_COLORS`,
  `START_LOADOUT`, доходы, `UNIT_POWER`, `BUILDING_POWER`,
  `LOGISTICS_RADIUS`, `LOGISTICS_CONNECT_RADIUS`), `SessionConfig` (включая
  `spawn_mode`), `player_color_for_letter`.
- **errors.py** — доменные исключения (`DomainError`, `InvalidSessionConfig`,
  `MapGenerationError`, `StorageError`, `SessionNotFound`, `RegistrationClosed`,
  `LoginAlreadyTaken`, `NoFreeLetterAvailable`, `NoFreeStarAvailable`,
  `SessionAlreadyStarted`, `InvalidCredentials`, `SessionFinished`,
  `SessionNotFinished`, `SessionAlreadyArchived`).
- **letter_allocator.py** — `PlayerLetterAllocator`: выдача букв `A..Z`, затем
  `a..z`.
- **poisson_disk.py** — Poisson disk sampling по Бридсону.
- **map_generator.py** — генерация карты: валидация конфига, точки из
  `poisson_disk`, отбор `target_location_count`, остаток — в
  `reserve_locations` (звёзды резерва), назначение типов по долям, id
  `star_001` / `ast_001` / `cry_001`, резерв `reserve_001`.
- **logistics.py** — радиусы и компоненты связности логистических центров
  (`city`, `logistics_hub`), связь при `dist ≤ 2R`, «соединено с вратами»,
  `location_in_logistics_zone`.
- **resource_ledger.py** — `ResourceProjection` и `project_resources`; доход
  от города (+1 металл) и добытчиков (+2 по типу локации, только в зоне
  логистики, соединённой с вратами), списание стоимости действий.
- **validation_rules.py** — `ActionValidation`, `side_power`,
  `power_against`, `owners_on_location`, проверки стройки (нет чужих зданий,
  есть свой объект, своя сила ≥ вражеской, верфь/врата требуют город, хаб не
  в городе), производства (своя верфь, не занята), перемещения (радиус, одно
  на юнит, маршрут по графу соседства через BFS), отмены (только текущий ход),
  боя (свои юниты, чужие объекты или нейтральные здания, сила, выбор цели при
  нескольких противниках, ничья без чужих юнитов не бой). Вспомогательные:
  `build_neighbor_graph` (граф соседства за O(N²)), `build_reachable_from`
  (BFS-множество достижимых), `_build_route` (BFS-маршрут).
- **battle.py** — `BattleResult`, `resolve_battle`: победа/поражение/ничья,
  потери по формуле `x = сила_проигравшего // 2`, сортировка юнитов по
  `SCORE_WEIGHTS`, переход зданий (включая нейтральные) победителю.
- **actions.py** — `ActionDescriptor` для меню доступных действий.

## infrastructure/

Файловая система, блокировки, атомарная запись, пароли, сериализация, конфиг.

- **atomic_writer.py** — `atomic_write_json` (временный файл + `os.replace`),
  `read_json`.
- **file_lock.py** — `exclusive_lock`: POSIX `fcntl`, Windows `msvcrt`.
- **password.py** — `hash_password` / `verify_password` (sha256 + соль).
- **config.py** — `AppConfig`: `sessions_root`, `secret_key`, `admin_token`,
  `static_dir`; чтение из env (`COSMIC_SESSIONS_ROOT`, `COSMIC_SECRET`,
  `COSMIC_ADMIN_TOKEN`, `COSMIC_STATIC_DIR`) и `config.json`.
- **serialization.py** — `to_dict`/`from_dict` для `Player`, `Session`
  (без игроков; `session_from_dict` принимает `players` отдельно), `GameMap`
  (включая `reserve`), `Location`, `Building`, `Unit` (включая `route`).
- **serialization_config.py** — сериализация `SessionConfig` (включая
  `spawn_mode`).
- **repositories/** — JSON-репозитории:
  - `base.py` — `JsonFileRepository` (`exists`, `load_raw`, `save_raw`).
  - `session_repo.py` — `session.json` (id, статус, ход, `used_letters`,
    `registration_open`; без игроков).
  - `config_repo.py` — `config.json` (`SessionConfig`).
  - `players_repo.py` — `players.json` (единственный источник истины по
    игрокам).
  - `map_repo.py` — `map.json` (`GameMap`, включая `reserve`).
  - `state_repo.py` — снапшоты `state/turn_NNN.json`.
  - `orders_repo.py` — черновики `orders/turn_NNN/player_X.json`.
  - `log_repo.py` — логи `logs/turn_NNN.log.jsonl`.
  - `report_repo.py` — `reports/final_scores.json`.
  - `archive_repo.py` — `archive/final_map.json`.

## services/

Прикладные сервисы: оркестрация домена, репозиториев и инфраструктуры.

- **session_service.py** — жизненный цикл сессии: `create_session` (с
  архивацией существующей в `_archive/{id}_{ts}`), `load_session`,
  `save_session`, `start_game`. Собирает `Session` из `session.json` и
  `players.json`.
- **registration_service.py** — `register` (проверка регистрации, логина,
  буква, пароль, стартовое размещение, откат при `NoFreeStarAvailable`),
  `authenticate`.
- **start_placement_service.py** — `place_start`: спавн на свободной звезде
  (без объектов и владельца) или на резервной (по `spawn_mode` или при
  отсутствии свободных), стартовый набор (`city`, `shipyard`, `gate`,
  `scout`), сохранение карты и снапшота.
- **order_validation_service.py** — `validate(session_id, login, actions,
  build_available=True)`: ресурсный прогноз, проверка действий (включая
  `battle` с `target_login`), `available_actions` (стройка, производство,
  перемещения через BFS от юнита, бой). Граф соседства строится один раз.
- **view_service.py** — `build_view`: `GameViewModel` для игрока — локации,
  здания, юниты (с `owner_login`), стройки, `rules` (включая
  `unit_power`/`building_power`, `logistics_radius`,
  `logistics_connect_radius`), `draft`, `available_actions`. Владелец
  локации для окраски берётся по фактической верфи.
- **turn_service.py** — `run_turn`/`try_auto_turn`: фазы
  `income → construction → unit_production → movement → battle → cleanup`;
  бой, пересчёт владельцев локаций, удаление игроков без верфи; автоход при
  сохранении всеми игроками; блокировка через `exclusive_lock`. При
  достройке города хаб в локации удаляется (скидка на город учитывается при
  стройке).
- **scoring_service.py** — подсчёт очков с учётом готовых и строящихся
  объектов.
- **finish_game_service.py** — `finish`: очки, отчёт, статус `finished`.
- **archive_service.py** — `archive`: `archive/final_map.json`, статус
  `archived`.

## rendering/

Серверный рендеринг: `GameViewModel` → HTML/SVG.

- **view_model.py** — dataclass'ы view-модели (`GameViewModel`, `PlayerView`,
  `LocationView`, `BuildingView`, `UnitView`, `ConstructionSiteView`,
  `DraftActionView`, `RulesView`, `ResourceProjectionView`), `to_dict()` для
  HTML и JSON.
- **svg_map.py** — SVG-карта: цветные кружки по типу локации (`★`, `●`, `◆`),
  обводка по владельцу верфи, здания, юниты, стройки, буквы владельцев,
  отступы `PAD`.
- **resource_panel.py** — панель ресурсов (три числа: итог, доход, затраты).
- **action_menu.py** — запасное меню действий (не выводится на страницу).
- **page.py** — HTML-страница: SVG, панель ресурсов, номер хода, кнопка
  «Save turn», кнопка логистики, контекстное меню, встроенный JSON
  view-модели, `/static/client.js`.

## api/

Слой FastAPI: контроллеры, зависимости, безопасность, ошибки.

- **app.py** — `create_app(config)`: сервисы в `app.state`, роутеры,
  обработчик доменных ошибок, статика.
- **deps.py** — зависимости FastAPI (`get_config`, `get_session_service`,
  `get_registration_service`, `get_view_service`, `get_validation_service`,
  `get_turn_service`, `get_start_placement_service`, `auth_ctx`,
  `admin_guard`).
- **security.py** — подпись/проверка токена (HMAC-SHA256), `require_auth`
  (cookie `session_token`), `require_admin` (`X-Admin-Token`).
- **errors.py** — единый JSON ошибок (`{"error": {"code", "message"}}`).
- **auth.py** — `POST /auth/login`, `POST /auth/logout`.
- **register.py** — `POST /register`.
- **game.py** — `GET /game/{id}` (HTML, редирект на `/login` без
  авторизации), `GET /game/{id}/view`, `GET/POST /game/{id}/draft`
  (`save_draft` без `available_actions`, возвращает `turn`/`status` для
  условного перезапроса view; автоход через `try_auto_turn`).
- **admin.py** — `POST /admin/sessions`, `start`, `turn`, `finish`, `archive`,
  `GET logs`, `POST /players/{login}/remove` (с пересчётом владельцев
  локаций), `POST /spawn-mode`.
- **login_page.py** — `GET /login` (HTML-форма; если сессия одна, поле
  `session_id` заполняется автоматически).

## scripts/

Локальные CLI-скрипты администрирования.

- **admin.py** — команды: `create-session`, `status`, `register`, `players`,
  `set-registration`, `start`, `turn`, `finish`, `archive`, `logs`, `token`,
  `remove-player`, `set-spawn-mode`. Использует те же сервисы, что и API.

## static/

Клиентские ES-модули (vanilla JS). Точка входа — `client.js`.

- **client.js** — инициализация: `initState` из встроенного JSON, `renderAll`,
  привязка обработчиков.
- **state.js** — глобальное состояние клиента (`view`, `draft`,
  `pendingMove`, `logisticsMode` (`off`/`r1`/`r2`), `mapView`
  (`scale`/`offsetX`/`offsetY`), `_neighborGraph` и др.), мутаторы.
- **api_client.js** — `fetchView`, `saveDraft`.
- **map_render.js** — отрисовка SVG: локации, здания, юниты, стройки,
  черновики, маршруты (старый `unit.route` скрывается при наличии нового
  `move_unit` в черновике), логистика (R1/R2, группировка компонент, врата,
  три режима, превью), радиус перемещения, hover-путь. Экспортирует `SCALE`;
  после перерисовки шлёт события `map-rendered` и `draft-updated`.
- **map_view.js** — зум (колесо, относительно курсора) и панорамирование
  (перетаскивание в единицах viewBox); границы по контенту карты с полем
  `MARGIN`; динамический минимальный масштаб; переприменение трансформа на
  `mouseup`, старте, `map-rendered`, `resize`.
- **interaction.js** — обработка кликов: выбор юнита/локации, перемещение,
  отмена боя, открытие меню.
- **building_menu.js** — контекстное меню локации: стройка (с ценой, скидкой
  за хаб, отменой), производство, бой (с выбором цели при нескольких
  противниках), превью логистики при наведении на город/хаб.
- **movement.js** — выбор юнита, назначение перемещения, отмена.
- **validation.js** — клиентская валидация: `canBuildAt`, `canProduceAt`,
  `canBattleAgainst`, `canMoveUnit`, `buildRoute` (BFS по графу соседства),
  `projection`, `cityCostWithHub` и др. Граф соседства кэшируется.
- **rules.js** — доступ к `rules` из view (`costFor`, `buildableOn`,
  `scoutRange`, `logisticsRadius`, `logisticsConnectRadius`, силы, цвета).
- **resource_panel.js** — панель ресурсов (обновляется по `draft-updated`).
- **save_turn.js** — сохранение черновика; `fetchView` только если ход
  изменился (автоход).
- **logistics_view.js** — кнопка логистики: циклическое переключение
  `off → r1 → r2 → off`.

## tests/

pytest, структура зеркалит слои.

- **conftest.py** — фикстуры: `tmp_sessions_root`, `app_config`, `client`,
  `services`, `basic_config`.
- **domain/** — `test_letter_allocator`, `test_poisson_disk`,
  `test_map_generator`, `test_resource_ledger`, `test_validation_rules`,
  `test_battle`, `test_logistics`.
- **infrastructure/** — `test_password`, `test_serialization`.
- **services/** — `test_registration`, `test_turn_service`, `test_scoring`.
- **api/** — `test_smoke` (создание сессии, регистрация, логин, `GET /view`,
  `POST /draft`, 401 без авторизации).

## Данные сессии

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

## Запуск и окружение

bash
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows
pip install -r requirements.txt
uvicorn api.app:app --reload --port 8000

Переменные окружения:

- `COSMIC_SESSIONS_ROOT` — директория сессий (по умолчанию `./sessions` или
  значение из `config.json`).
- `COSMIC_SECRET` — секрет подписи cookie (если не задан, генерируется при
  старте).
- `COSMIC_ADMIN_TOKEN` — токен админа для `X-Admin-Token` (по умолчанию
  `admin`).
- `COSMIC_STATIC_DIR` — директория статики (по умолчанию `./static`).