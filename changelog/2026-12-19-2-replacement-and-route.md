# 2026-12-19 — замещение зданий, маршрут перемещения, версия карты

## Резюме

Механика замещения зданий (`replaces`/`replace_cost`), клиентский маршрут перемещения (`route` в `move_unit`), версия карты (`map_version`) и клиентский кэш графа соседства.

## Подробно

### Замещение зданий

- В `defaults.json` у здания появились поля `replaces` (список типов, которые оно замещает) и `replace_cost` (стоимость замещения). В базовой конфигурации: `city` замещает `logistics_hub` за 12 металла + 5 кристаллов (вместо обычных 15/5).
- **Стоимость**: `resource_ledger.action_cost(action, overrides, location_buildings)` — если у здания есть `replaces` и в локации есть своё здание типа из `replaces` — возвращается `replace_cost` (иначе `cost`). `project_resources` передаёт свои здания локации для `BuildBuildingAction`.
- **Условия** — те же, что у обычной стройки (`buildable_on`, `requires`, `not_with`, сила). Дополнительно:
  - `check_build_building(..., construction_sites)` — `not_with` проверяет и готовые здания, и стройки (`target_kind == "building"`, `type_name == nw`); плюс отказ, если здание этого типа уже строится в локации.
  - Хаб нельзя строить, если в локации есть город или город строится (`not_with: ["city"]`); город при хабе — можно (у города `not_with` нет), стоимость — `replace_cost`.
- **Удаление замещаемого** — при достройке (`turn_service._advance_building_sites`): если у достроенного здания есть `replaces`, удаляются свои здания типов из `replaces` в локации (кроме только что достроенного) и стройки этих типов. Работает даже если стройка не была «заменой» (хаб мог быть построен до города; город при хабе — можно).
- **Отмена стройки** — возврат по `replace_cost`, если в локации есть своё здание из `replaces`, иначе по `cost`.
- **Интерфейс** — замещение не выделяется: в меню — обычный пункт «Build <type>», цена — эффективная (`costForAt` в `validation.js` — `replace_cost`, если в локации есть своё здание из `replaces`, иначе `cost`). Пункты для уже построенных зданий в локации не показываются (`building_menu.js` — `continue`, если `hasOwnBuildingOfType`).
- **Клиент**: `validation.js` — `costForAt(typeName, locationId)` (эффективная стоимость), `projection()`/`canAffordFor` — по `costForAt`; `cityCostWithHub` убран; `building_menu.js` — `costTitle` по `costForAt`, скрытие уже построенных.

### Маршрут перемещения

- `MoveUnitAction` получил поле `route: list[str]` (список id локаций — без текущей, включая цель).
- **Клиент** строит маршрут BFS (`buildRoute(source, target, range)` в `validation.js`, кэш графа по range в `state._neighborGraphs`) и передаёт его в действии `move_unit` (`movement.js` `tryMoveTo` — если цель дальше range, `route = buildRoute(...)`; `save_turn.js` — `normalizeForServer` передаёт `route`).
- **Сервер** больше не строит BFS для применения/валидации: `check_move_unit` — если цель в радиусе range — ок (route не нужен); если дальше — `route` обязателен и валидируется (`_route_is_valid`: локации существуют; каждый шаг ≤ range; последний == цель). Принимается **любой валидный** маршрут (не обязательно BFS-кратчайший — на будущее для ручной очереди ходов). Без `route` при дальнем перемещении — отказ («route required for long move»).
- `_movement_phase` — при коротком перемещении юнит сразу перемещается; при длинном — `unit.route = list(action.route)`; в конце фазы — `pop(0)` (шаг на первую локацию маршрута).
- `_parse_actions`/`_actions_from_raw` (api/game, turn_service, view_service) — читают `route`; `DraftActionIn` — поле `route`.
- `build_neighbor_graph`/`_build_route`/`build_reachable_from` остаются для `_build_available_actions` (не в горячем пути); из `validate` убран `build_neighbor_graph` (больше не используется `check_move_unit`).
- **Клиентский граф**: `neighborGraph(range)` — кэш `state._neighborGraphs[range]`; BFS — по готовому графу. `routeFor` (map_render) — с range юнита, кэш по `(src, dst, range)`.

### Версия карты и кэш графа

- `GameMap.version` (по умолчанию 1); `map_to_dict`/`map_from_dict` — поле `version`.
- `start_placement_service.place_start` — при спавне из резерва (добавление локации в `locations`) `game_map.version += 1`.
- `GameViewModel.map_version`; `view_service.build_view` — `map_version=game_map.version`; `to_dict` — `map_version`.
- **Клиент**: `state._mapVersion`; `initState` сбрасывает `_neighborGraphs`/`routeCache` только если `view.map_version !== state._mapVersion` (карта изменилась — спавн из резерва). Иначе граф сохраняется между `initState` (не перестраивается на каждый `save_turn`/`fetchView`).

### Прочее

- `apply_patches.py`: `patch-def` — дедупликация (несколько одинаковых вхождений → одно; разные → ошибка); `patch-add-def` — пропуск, если определение уже есть; идемпотентность (если тело уже равно — skip). `_find_def_matches`/`_bounds_from_start`; для JS `_bounds_from_start` — по балансу `{`/`}` (включает закрывающую `}`).
- Тесты: `test_replace_cost_when_replaces_present`, `test_city_allowed_with_hub`, `test_hub_not_allowed_with_city_under_construction`, `test_city_replaces_hub_on_finish`, `test_long_move_requires_route`, `test_long_move_with_valid_route`, `test_long_move_with_invalid_route_step`.

## Изменённые файлы (сводка)

| Файл | Что |
|---|---|
| `game/config/defaults.json` | `city`: `replaces`, `replace_cost` |
| `game/domain/resource_ledger.py` | `action_cost(..., location_buildings)`; `project_resources` — свои здания локации |
| `game/domain/validation_rules.py` | `check_build_building(..., construction_sites)` — `not_with` со стройками, «уже строится»; `check_move_unit` — валидация `route` (`_route_is_valid`), без BFS |
| `game/domain/models.py` | `MoveUnitAction.route`; `GameMap.version` |
| `game/services/turn_service.py` | `_construction_phase`/`_advance_building_sites` — `replaces`/`replace_cost`; `_movement_phase` — `route`; `_actions_from_raw` — `route` |
| `game/services/order_validation_service.py` | `validate` — без `build_neighbor_graph`; `check_build_building` с `construction_sites`; `_build_available_actions` — per-unit range |
| `game/services/start_placement_service.py` | `game_map.version += 1` при спавне из резерва |
| `game/services/view_service.py` | `map_version`; `_actions_from_raw` — `route` |
| `game/infrastructure/serialization.py` | `map_to_dict`/`map_from_dict` — `version` |
| `game/rendering/view_model.py` | `GameViewModel.map_version`; `to_dict` |
| `game/api/game.py` | `DraftActionIn.route`; `_parse_actions` — `route` |
| `game/static/validation.js` | `costForAt` (замещение); `buildRoute` BFS; `neighborGraph` (кэш по range); `canMoveUnit` — range юнита |
| `game/static/movement.js` | `tryMoveTo` — `route` (BFS) для дальних |
| `game/static/building_menu.js` | `costTitle` по `costForAt`; скрытие уже построенных |
| `game/static/save_turn.js` | `normalizeForServer` — `route` |
| `game/static/map_render.js` | `routeFor(src, dst, range)`; вызовы с range юнита |
| `game/static/state.js` | `_mapVersion`, `_neighborGraphs`; `initState` — сброс кэша только при смене `map_version` |
| `game/tests/**` | Новые тесты (замещение, route) |
