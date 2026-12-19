# 2026-12-19 — конфиг, overrides, теги, динамические ресурсы/локации

## Резюме

Большой рефакторинг: все характеристики зданий/юнитов/локаций/ресурсов вынесены в `game/config/defaults.json` (движок вокруг конфига). Введены overrides (слои `object → player → all_players → defaults`), теги поведения, динамические ресурсы (`Player.resources: dict`) и абстрактные локации (`Location.type: str`). `GameRules` очищен от сущностных констант. Клиент переведён на новую структуру `rules`/`player.resources`/`render`.

## Подробно

### Конфиг (`game/config/defaults.json`, version 3)

- Секции `locations`, `resources`, `units`, `buildings`; у каждой записи — `tags`, `render` (отображение), `cost`, `build_turns`, `power`, `score_weight`, `income`/`income_by_location`, `buildable_on`, `requires`, `not_with`, `range` (для юнитов).
- `start_loadout.resources` (словарь ресурс → количество) вместо `metal`/`crystals` в корне.
- `logistics.radius` — из конфига.
- Идентичность (тип) — ключ записи в JSON, не тег. Теги — только поведение (`logistics_center`, `gate`, `income_source`, `extractor`, `can_produce`, `movable`, `can_fight`, `hub`, `star`).
- `requires`/`not_with` — поля-списки типов (имён записей), а не теги; `buildable_on` — список типов локаций; `income_by_location` — словарь `локация → {ресурс: количество}`.

### Overrides (`game/domain/stats.py`, `game/services/stats_cache.py`, `game/services/overrides_service.py`)

- `overrides.json` сессии: `all_players`, `players`, `objects`.
- Резолв: `object → player → all_players → defaults` (глубокий мерж; `@default` — «не переопределять»; `tags` + `inherit_tags`: `true` — добавить к нижнему слою, `false` — заменить).
- `resolve_unit_stats`/`resolve_building_stats`/`resolve_location_stats`/`resolve_resource_stats`; `resource_score_weight`.
- `StatsCache` — кэш эффективных статов на ход (инвалидация по mtime `overrides.json` и смене хода).
- API: `POST/GET/DELETE /admin/sessions/{id}/overrides`; CLI: `set-override`, `show-overrides`, `clear-override`.

### Домен по тегам/полям

- `logistics`: центры — по тегу `logistics_center` (здания и юниты); врата — по тегу `gate`; `connected_components`/`location_in_logistics_zone` — с `units`/`overrides`.
- `resource_ledger`: доход — по `income_source`/`extractor` + `income`/`income_by_location`; `compute_income` → `dict[str, int]`; `action_cost` → `dict[str, int]`; `ResourceProjection` — словари `current`/`income`/`spent`, `expected(name)`, `valid`.
- `validation_rules`: `buildable_on` из статов; `requires`/`not_with` — циклами по типам; `can_produce` — тег; `movable` + `range` — тег/статы; `can_fight` — тег; `side_power`/`power_against` — с overrides; `build_neighbor_graph` — с `range_override`.
- `battle`: `resolve_battle`/`_mark_losses`/`_sort_units_by_score` — с overrides.
- `turn_service`: overrides через `StatsCache` во все фазы; `_recompute_location_owners` — по тегу `can_produce`; `_remove_players_without_shipyard` — по `can_produce`; `_advance_building_sites` — удаление хаба по тегу `hub` при достройке `logistics_center` (не `hub`).
- `start_placement_service`: спавн на локации с тегом `star`; резерв — тип из конфига (первая локация с тегом `star`).
- `map_generator`: `location_ratios` (словарь тип → доля) вместо `star_ratio`/`asteroid_ratio`/`crystal_ratio`; `Location(type=...)`; резерв — тип с тегом `star`.
- `player_removal_service`: владелец локации — по тегу `can_produce`.
- `scoring_service`: сумма `score_weight` по объектам (готовым и строящимся) + ресурсы по `resource_score_weight` (с overrides); `details` — динамический по типам/ресурсам.
- `view_service._build_rules(login, overrides)` — эффективные `locations`/`resources`/`buildings`/`units` (с overrides) для клиента.

### Модели

- `Player.resources: dict[str, int]` (вместо `metal`/`crystals`).
- `Location.type: str` (убраны `Star`/`AsteroidField`/`CrystalField`, `LocationType`).
- `Building.type: str`, `Unit.type: str` (убраны `BuildingType`/`UnitType`/`ResourceType`).
- `BuildBuildingAction.building_type: str`, `ProduceUnitAction.unit_type: str`.

### Клиент

- `rules.js`: `rules()` → новая структура; `costFor`/`buildTurnsFor`/`buildableOn`/`scoutRange`/`unitPower`/`buildingPower`/`tagsFor`/`hasTag`/`locationRender`/`resourceRender` — обёртки над `rules`.
- `validation.js`: проверки по тегам/полям (`can_produce`, `can_fight`, `movable`, `requires`, `not_with`), `projection()` — по `player.resources` (динамически).
- `resource_panel.js`: рендер по `projection()` (динамически), имя ресурса — из `resourceRender`.
- `map_render.js`: `LOCATION_STYLE` убран — `locationRender(loc.type)` из `rules.locations`.
- `building_menu.js`: `costTitle` по словарю `cost`; `hasShipyard` — по тегу `can_produce`; `isLogistics` — по тегу `logistics_center`.

### Удалено

- Все `desc.md`, `план ии.md`.
- Сущностные константы из `GameRules` (`COST_METAL`, `COST_CRYSTALS`, `BUILD_TURNS`, `SCOUT_RANGE`, `EXTRACTOR_INCOME`, `CITY_INCOME`, `BUILDABLE_BUILDINGS`, `UNIT_POWER`, `BUILDING_POWER`, `SCORE_WEIGHTS`, `START_METAL`, `START_CRYSTALS`, `LOGISTICS_RADIUS`, `LOGISTICS_CONNECT_RADIUS`). Оставлены движковые: `SESSION_TURNS`, `TURN_PHASES`, `PLAYER_LETTERS`, `PLAYER_COLORS`.
- `BuildingType`/`UnitType`/`ResourceType` enums, `LocationType`, подклассы `Location`.

## Изменённые файлы (сводка)

| Файл | Что |
|---|---|
| `game/config/defaults.json` | Новая структура (locations/resources/units/buildings, render, requires/not_with, start_loadout.resources) |
| `game/domain/stats.py` | resolve_*, deep_merge_stats, resource_score_weight, location/resource types |
| `game/services/stats_cache.py` | Кэш эффективных статов на ход |
| `game/services/overrides_service.py` | Управление overrides.json |
| `game/domain/tags.py` | Теги поведения + `has_tag` |
| `game/domain/models.py` | `Player.resources`, `Location.type: str`, `Building.type: str`, `Unit.type: str` |
| `game/domain/game_rules.py` | Только движковые константы; `SessionConfig.location_ratios` |
| `game/domain/logistics.py`, `resource_ledger.py`, `validation_rules.py`, `battle.py` | По тегам/полям, с overrides |
| `game/domain/map_generator.py` | `location_ratios`, `Location(type=...)`, резерв по тегу `star` |
| `game/services/turn_service.py`, `scoring_service.py`, `view_service.py`, `order_validation_service.py`, `start_placement_service.py`, `player_removal_service.py` | По тегам/полям, overrides через `StatsCache` |
| `game/rendering/view_model.py`, `resource_panel.py` | `PlayerView.resources`, `RulesView` новая структура |
| `game/api/admin.py`, `api/game.py`, `scripts/admin.py` | Overrides API/CLI, `location_ratios`, `projection` по ресурсам |
| `game/infrastructure/serialization.py`, `serialization_config.py` | Строковые типы, `resources`, `location_ratios` |
| `game/static/rules.js`, `validation.js`, `resource_panel.js`, `map_render.js`, `building_menu.js` | Новая структура `rules`/`resources`, теги, `render` |
| `game/tests/**` | Под новые модели/структуры |
