# Архитектура Cosmic Clusters

Документ описывает слои, зависимости и структуру проекта. Правила игры с точки
зрения игрока — в `Механики.md`, история обновлений — в `changelog/`.

## Слои и зависимости

```
api → services → domain
api → rendering
services → infrastructure → domain
```

- **domain** — ядро: модели, правила, генерация карты, бой, логистика, валидация, статистика/теги. Не знает о FastAPI, файлах, рендеринге, сериализации.
- **infrastructure** — файловая система, блокировки, атомарная запись, пароли, сериализация, конфиг, JSON-репозитории.
- **services** — оркестрация: сессии, регистрация, стартовое размещение, ход, валидация черновиков, view-модель, очки, завершение, архив, overrides, кэш статов.
- **rendering** — серверный рендеринг: `GameViewModel` → HTML/SVG.
- **api** — FastAPI: контроллеры, зависимости, безопасность, ошибки.
- **scripts** — CLI-администрирование (те же сервисы, что и в API).
- **static** — клиентские ES-модули (vanilla JS).
- **tests** — pytest, структура зеркалит слои.

## Движок вокруг конфига

Все характеристики зданий/юнитов/локаций/ресурсов — в `game/config/defaults.json` (version 3):
- `locations` — типы локаций (`star`, `asteroid_field`, `crystal_field`, ...): `default_ratio`, `tags`, `render`.
- `resources` — ресурсы (`metal`, `crystals`, ...): `score_weight`, `render`.
- `units` — юниты (`scout`, ...): `cost`, `build_turns`, `power`, `range`, `score_weight`, `tags`, `render`.
- `buildings` — здания (`city`, `shipyard`, `extractor`, `gate`, `logistics_hub`, ...): `cost`, `replace_cost`/`replaces` (замещение), `build_turns`, `power`, `score_weight`, `income`/`income_by_location`, `buildable_on`, `requires`, `not_with`, `tags`, `render`.
- `logistics.radius`, `start_loadout.resources`/`buildings`/`units`.

Идентичность (тип) — ключ записи в JSON, не тег. Теги — только поведение: `logistics_center`, `gate`, `income_source`, `extractor`, `can_produce`, `movable`, `can_fight`, `hub`, `star`. Код проверяет теги (`has_tag`), а не конкретные имена типов.

`GameRules` (`domain/game_rules.py`) содержит только движковые константы: `SESSION_TURNS`, `TURN_PHASES`, `PLAYER_LETTERS`, `PLAYER_COLORS`. Сущностные константы удалены.

### Overrides

`overrides.json` сессии (репозиторий `OverridesRepository`): слои `all_players`, `players`, `objects`. Резолв (`domain/stats.py`): `object → player → all_players → defaults` (глубокий мерж; `@default` — «не переопределять»; `tags` + `inherit_tags`: `true` — добавить к нижнему слою, `false` — заменить). `StatsCache` (`services/stats_cache.py`) — кэш эффективных статов на ход (инвалидация по mtime `overrides.json` и смене хода). `OverridesService` — управление; API `POST/GET/DELETE /admin/sessions/{id}/overrides`, CLI `set-override`/`show-overrides`/`clear-override`.

### Модели

- `Player.resources: dict[str, int]` — ресурсы по именам из `resources`.
- `Location.type: str` — имя из `locations`; `Building.type: str`, `Unit.type: str` — имена из `buildings`/`units`.
- `BuildBuildingAction.building_type: str`, `option_index: int | None`; `ProduceUnitAction.unit_type: str`; `MoveUnitAction.route: list[str]`; `DemolishAction(target_kind, target_id)`.
- `build_options` у зданий (варианты: `cost`, `min_builder_level`, `require_own_object`, `buildable_on`, `requires` (в т.ч. `logistics_zone`), `not_with`, `replace`, `priority`); `ConstructionSite.replace_types`/`min_builder_level`.
- `rules.tag_groups` — группы тегов (для `requires`/`not_with`/`replaces`/`buildable_on`); `LocationView.logistics_in_zone` — локация в логистической зоне (для `logistics_zone_build`).
- `GameMap.version: int` — версия карты (увеличивается при спавне из резерва; отдаётся в view как `map_version`; клиент сбрасывает кэш графа соседства только при смене версии).

## Структура

```
game/
  config/                 # defaults.json
  domain/                 # модели, правила, генерация карты, бой, логистика, статистика/теги
  infrastructure/         # файлы, репозитории, сериализация, конфиг
    repositories/
  services/               # сессии, регистрация, ход, очки, архив, view, overrides, кэш статов
  rendering/              # HTML/SVG
  api/                    # FastAPI
  scripts/                # CLI-администрирование
  static/                 # клиентские JS-модули
  tests/                  # pytest
  sessions/               # данные сессий (создаётся во время работы)
```

## domain/

- **models.py** — `Session`, `Player` (с `resources`), `GameMap`, `Location` (`type: str`), `Building` (`type: str`), `Unit` (`type: str`, `route`), `ConstructionSite`, действия (`BuildBuildingAction` с `building_type: str`, `ProduceUnitAction` с `unit_type: str`, `MoveUnitAction`, `CancelConstructionAction`, `BattleAction`), `OrderDraft`, `TurnSnapshot`, `GameLogEntry`, `ScoreReport`, `SessionStatus`.
- **game_rules.py** — `GameRules` (движковые константы), `SessionConfig` (с `location_ratios: dict[str, float]`), `player_color_for_letter`.
- **stats.py** — `load_defaults`/`reload_defaults`, `unit_stats`/`building_stats`/`location_stats`/`resource_stats`, `resolve_*` (с overrides), `deep_merge_stats`, `resource_score_weight`, `logistics_radius`, `start_loadout`, `location_types`/`resource_types`/`building_types`/`unit_types`. В `resolve_*` из эффективных статов убирается `inherit_tags`.
- **tags.py** — константы тегов поведения + `has_tag`, `expand_names` (разворот групп тегов).
- **errors.py** — доменные исключения.
- **letter_allocator.py** — выдача букв `A..Z`, `a..z`.
- **poisson_disk.py** — Poisson disk sampling по Бридсону.
- **map_generator.py** — генерация карты: валидация (`location_ratios` по `locations` из конфига), точки из `poisson_disk`, отбор `target_location_count`, остаток — в `reserve_locations` (тип с тегом `star`), назначение типов по долям, id `star_001`/`ast_001`/`cry_001` (префикс по типу; для неизвестных — сам тип).
- **logistics.py** — `logistics_centers(buildings, units, overrides)` (по тегу `logistics_center`), `has_gate_at` (по тегу `gate`), `connected_components`, `location_in_logistics_zone`; связь при `dist ≤ 2R`, `R` — из `logistics.radius`.
- **resource_ledger.py** — `ResourceProjection`, `compute_income`, `action_cost(action, overrides, location_buildings, location_units, game_map, login, buildings, units, construction_sites)` (стоимость выбранного варианта `build_options` через `select_build_option`), `project_resources`.
- **validation_rules.py** — `ActionValidation`, `side_power`, `power_against`, `owners_on_location`, `_option_matches`, `select_build_option` (варианты `build_options`: `buildable_on`/`requires`/`not_with`/`require_own_object`/`min_builder_level`/`replace`; псевдо-тег `logistics_zone`; группы), `check_build_building` (через `select_build_option`, «уже есть/строится», чужие здания, сила), `check_produce_unit`, `check_move_unit` (валидация `route`), `check_cancel_construction` (в любой ход), `check_demolish`, `check_battle` (`_check_battle_against`), `build_neighbor_graph`, `build_reachable_from`, `_build_route`.
- **battle.py** — `BattleResult`, `resolve_battle` (с overrides): победа/поражение/ничья, потери `x = сила_проигравшего // 2`, сортировка юнитов по `score_weight`, переход зданий (включая нейтральные) победителю.
- **actions.py** — `ActionDescriptor` для меню доступных действий.

## infrastructure/

- **atomic_writer.py** — `atomic_write_json`, `read_json`.
- **file_lock.py** — `exclusive_lock` (POSIX `fcntl`, Windows `msvcrt`).
- **password.py** — `hash_password`/`verify_password` (sha256 + соль).
- **config.py** — `AppConfig` (env: `COSMIC_SESSIONS_ROOT`, `COSMIC_SECRET`, `COSMIC_ADMIN_TOKEN`, `COSMIC_STATIC_DIR`; `config.json`).
- **serialization.py** — `to_dict`/`from_dict` для `Player` (с `resources`), `Session`, `GameMap` (с `reserve`), `Location` (`type: str`), `Building` (`type: str`), `Unit` (`type: str`, `route`).
- **serialization_config.py** — `SessionConfig` (с `location_ratios`).
- **repositories/** — `session.json`, `config.json`, `players.json`, `map.json`, `map/turn_NNN.json` (снапшот карты на ход), `state/turn_NNN.json`, `moves/turn_NNN.json` (перемещения за ход), `orders/turn_NNN/player_X.json`, `logs/turn_NNN.log.jsonl`, `reports/final_scores.json`, `archive/final_map.json`, `overrides.json`.

## services/

- **session_service.py** — жизненный цикл сессии (архивация существующей в `_archive/{id}_{ts}`), `start_game`.
- **registration_service.py** — `register` (логин `^[A-Za-z0-9_-]+$`, буква, пароль, стартовое размещение, откат при `NoFreeStarAvailable`), `authenticate`.
- **start_placement_service.py** — `place_start`: спавн на локации с тегом `star` (свободной или из резерва по `spawn_mode`), стартовый набор (`start_loadout`), сохранение карты и снапшота.
- **order_validation_service.py** — `validate(session_id, login, actions, build_available=False)`: прогноз ресурсов, проверка действий (с overrides через `StatsCache`), `available_actions` (опционально; стройка/производство/перемещения через BFS/бой).
- **view_service.py** — `build_view(session_id, login, turn=None)`: `GameViewModel` (`locations`, `buildings`, `units`, `construction_sites`, `rules` + `tag_groups`, `draft`, `moves`, `viewing_turn`/`is_history`). История — `map/turn_N.json` + `state/turn_N.json` + `moves/turn_{N-1}.json`, `draft=[]`. `LocationView.owner_color` — цвет владельца любого здания (приоритет — верфь, иначе первый по букве); `owner_letter`/`gate_color` — по владельцу врат; `logistics_in_zone`; `cancellable` — для любого своего сайта.
- **turn_service.py** — `run_turn`/`try_auto_turn`: фазы `income → construction → unit_production → movement → battle → cleanup`; стройка — выбор варианта (`select_build_option`), списание `cost`, `ConstructionSite.replace_types`/`min_builder_level`; достройка — удаление `replace_types` (здания и юниты) с возвратом `demolish_refund`; шаг — только при наличии строителя (по `cs.min_builder_level`); `DemolishAction` (возврат `demolish_refund`); отмена стройки — возврат по `demolish_refund` в любой ход; перемещение — `route`, фактические перемещения в `moves/turn_NNN.json`; бой; пересчёт владельцев (по `can_produce`); удаление игроков без `can_produce`; `map/turn_NNN.json`; `exclusive_lock`.
- **scoring_service.py** — очки: сумма `score_weight` по объектам (готовым и строящимся) + ресурсы по `resource_score_weight` (с overrides); `details` — динамический.
- **finish_game_service.py**, **archive_service.py**, **player_removal_service.py** (удаление игрока; владелец локации — по `can_produce`), **overrides_service.py**, **stats_cache.py**.

## rendering/

- **view_model.py** — `GameViewModel` (`moves`/`viewing_turn`/`is_history`), `PlayerView`, `LocationView` (`logistics_in_zone`, `owner_color`, `owner_letter`, `gate_color`), `BuildingView`, `UnitView`, `ConstructionSiteView`, `DraftActionView` (`target_kind`/`target_id`/`option_index`), `MoveView` (`from_index`/`to_index`), `RulesView` (`tag_groups`), `to_dict()`.
- **svg_map.py** — SVG-карта: цвета/символы локаций, зданий и юнитов берутся из `rules` (`render` из конфига с overrides) — и на сервере, и на клиенте (в `map_render.js` — `unitRender`/`buildingRender`).
- **resource_panel.py** — панель ресурсов по `player.resources` (динамически).
- **page.py** — HTML-страница (SVG, панель, кнопки, контекстное меню, JSON view, `/static/client.js`); `_json_for_script` экранирует `</`.
- **action_menu.py** — запасное меню (не выводится).

## api/

- **app.py** — `create_app(config)`: сервисы в `app.state`, роутеры, обработчик доменных ошибок, статика.
- **deps.py** — зависимости FastAPI.
- **security.py** — HMAC-SHA256 токен, `require_auth` (cookie), `require_admin` (`X-Admin-Token`).
- **errors.py** — единый JSON ошибок.
- **auth.py** — `POST /auth/login`, `POST /auth/logout`.
- **register.py** — `POST /register`.
- **game.py** — `GET /game/{id}` (HTML), `GET /game/{id}/view?turn=N`, `GET/POST /game/{id}/draft` (`DraftActionIn` с `option_index`/`target_kind`/`target_id`; `save_draft` возвращает `turn`/`status`/`projection`; автоход).
- **admin.py** — `POST /admin/sessions` (`location_ratios`), `start`, `turn`, `finish`, `archive`, `GET logs`, `POST /players/{login}/remove`, `POST /spawn-mode`, `POST/GET/DELETE /overrides`.
- **login_page.py** — `GET /login` (если сессия одна — `session_id` подставляется).

## scripts/

- **admin.py** — `create-session` (`--ratios`), `demo` (сессия с дефолтами + регистрация `bob`/`pw`), `status`, `register`, `players` (с `resources`), `set-registration`, `start`, `turn`, `finish`, `archive`, `logs`, `token`, `remove-player`, `set-spawn-mode`, `set-override`, `show-overrides`, `clear-override`.

## static/

- **client.js** — инициализация.
- **history_view.js** — переключатель ходов (‹ N ›, «Current»), загрузка view с `?turn=N`, режим истории.
- **state.js** — состояние клиента (`view`, `draft`, `pendingMove`, `logisticsMode`, `mapView`, `viewingTurn`, `isHistory`, `_neighborGraphs`, ...).
- **api_client.js** — `fetchView`, `saveDraft`.
- **rules.js** — `rules()`, `costFor`, `buildTurnsFor`, `buildableOn` (по `build_options`), `buildOptions`, `defaultUnitRange`, `unitPower`, `buildingPower`, `tagsFor`, `hasTag`, `expandNames`, `locationRender`, `resourceRender`, `unitRender`, `buildingRender`, `logisticsRadius`, `logisticsConnectRadius`, `colorForLetter`.
- **validation.js** — `optionBaseMatches`/`optionBlockReason`/`candidateBuildOptions`/`selectBuildOptions` (варианты `build_options`: `buildable_on`, `requires` + `logistics_zone`, `not_with`, `require_own_object`, `min_builder_level`/`hasBuilderAt`, `replace`, `priority`/дедуп по `cost`), `canBuildAt`, `canProduceAt`, `canBattleAgainst`, `canMoveUnit`, `leavesOrphanConstruction`, `projection()` (с `cancel_construction` по `demolish_refund`, `option_index`), `costForAt(…, optionIndex)`, `canAffordCost`, `buildRoute`/`neighborGraph`.
- **map_render.js** — SVG: локации (цвет/символ — `locationRender`), здания/юниты, стройки, черновики, маршруты (`routeFor(src, dst, range)` — BFS), логистика (R1/R2, врата, три режима, превью), радиус перемещения, hover-путь; экспорт `SCALE`; события `map-rendered`/`draft-updated`.
- **map_view.js** — зум (колесо, относительно курсора) и панорамирование (в единицах viewBox); границы по контенту с `MARGIN`; динамический `MIN_SCALE`.
- **interaction.js** — клик по крестику отменяет демонтаж (`data-cancel-demolish`); в режиме истории клики игнорируются.
- **building_menu.js** — кандидаты `candidateBuildOptions` (активный / disabled с причиной), `option_index`, `costTitleFor`, `refundTitle`, производство по `rules().units`, «Demolish»/«Cancel demolish».
- **movement.js** — предупреждение о потере строителя (`leavesOrphanConstruction`).
- **resource_panel.js** — по `projection()`.
- **save_turn.js** — `demolish`/`option_index` в `normalizeForServer`, скрыт в режиме истории.
- **logistics_view.js** — три режима.
- **map_render.js** — траектории (`from_index`/`to_index`), крестики сноса/замещения, цвета из `rules`, буква локации по вратам (`gate_color`), подписи чужих зданий убраны.

## tests/

- **conftest.py** — фикстуры (`basic_config` с `location_ratios`).
- **domain/** — `test_letter_allocator`, `test_poisson_disk`, `test_map_generator`, `test_resource_ledger`, `test_validation_rules`, `test_battle`, `test_logistics`, `test_overrides`.
- **infrastructure/** — `test_password`, `test_serialization`.
- **services/** — `test_registration`, `test_turn_service`, `test_scoring`.
- **api/** — `test_smoke`.

## Данные сессии

```
sessions/{session_id}/
  session.json
  config.json               # SessionConfig (location_ratios, spawn_mode, ...)
  players.json              # Player.resources
  map.json                  # Location(type=...), reserve, version
  overrides.json            # all_players / players / objects
  map/turn_NNN.json         # снапшот карты на ход (для истории)
  state/turn_NNN.json       # Building(type=...), Unit(type=...), ConstructionSite
  moves/turn_NNN.json       # фактические перемещения за ход
  orders/turn_NNN/player_X.json
  logs/turn_NNN.log.jsonl
  reports/final_scores.json
  archive/final_map.json
  .lock
```

## Запуск и окружение

```bash
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows
pip install -r requirements.txt
uvicorn api.app:app --reload --port 8000
```

Переменные окружения: `COSMIC_SESSIONS_ROOT`, `COSMIC_SECRET`, `COSMIC_ADMIN_TOKEN`, `COSMIC_STATIC_DIR`.
