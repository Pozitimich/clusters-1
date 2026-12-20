# 2026-12-20 — фикс-патч: хардкод → теги/конфиг, баги

## Резюме

Убран хардкод имён типов (`city`, `shipyard`, `logistics_hub`, `gate`, `scout`) из клиентского и серверного кода — проверки переведены на теги и `rules` из конфига. Починены найденные баги (route: null, check_battle без target_login, spawn_mode, config.json, ошибки домена, inherit_tags, static_dir, login_page в create_app, scope в overrides, routeCache, projection с cancel_construction, жёсткий scout в меню, недостижимый маршрут, повторный move, not_with в черновике). Серверный рендер SVG переведён на `render` из `rules`.

## Подробно

### Хардкод → теги/конфиг

- **`static/map_render.js`**: `logisticsCentersFor` и `previewConnectsToGate` проверяют теги `logistics_center`/`gate` через `hasTag`, а не имена типов.
- **`static/building_menu.js`**: `isLogistics` — по тегу `logistics_center`; производство — цикл по всем юнитам из `rules().units` (не жёсткий `scout`); отмена производства — с фильтром по типу.
- **`static/rules.js`**: `scoutRange` → `defaultUnitRange` (range первого юнита с тегом `movable`); обновлены вызовы в `map_render.js`, `movement.js`, `validation.js`.
- **`rendering/svg_map.py`**: стили локаций/зданий/юнитов берутся из `view.rules` (конфиг с overrides), а не из зашитого `_LOCATION_STYLE`/цветов.

### Баги

- **`domain/validation_rules.py`**: `check_battle` при одном враге без `target_login` теперь проверяет силу (вынесено в `_check_battle_against`); удалён мёртвый `_has_own_city` (падал на `b.type.value`).
- **`api/game.py`**, **`services/turn_service.py`**, **`services/view_service.py`**: `route: null` больше не роняет `_parse_actions` (`list(d.get("route") or [])`).
- **`api/game.py`**: убран дубль поля `route` в `DraftActionIn`; ошибки `try_auto_turn` логируются.
- **`api/admin.py`**: `create_session` передаёт `spawn_mode` из запроса; `set_spawn_mode` не пишет `config.json` отдельно (нет рассинхрона с `session.json`); `scope` в overrides — `Literal` (400 вместо 500); `stats` — `Field(default_factory=dict)`; `ValueError` → 400.
- **`api/errors.py`**: `SessionFinished`/`SessionNotFinished`/`SessionAlreadyArchived` замаплены (403/409).
- **`api/app.py`**: `login_page.router` подключается внутри `create_app`.
- **`infrastructure/config.py`**: `static_dir` резолвится относительно корня проекта.
- **`services/stats_cache.py`**: при смене хода кэш статов для сессии очищается.
- **`domain/stats.py`**: `resolve_*_stats` убирают `inherit_tags` из эффективных статов.
- **`scripts/admin.py`**: `set-spawn-mode` не пишет `config.json` отдельно.
- Убраны дубли импортов/объявлений (`_LOGIN_RE`, `_stats`, `build_neighbor_graph`, неиспользуемые импорты).

### Клиент (UX)

- **`static/validation.js`**: `projection()` учитывает `cancel_construction` (возврат ресурсов); `canBuildAt` учитывает `not_with` по черновикам; `canMoveUnit` не даёт второй приказ на юнит; `activeDraftUnitProductionAt`/`activeUnitConstructionSiteAt`/`busyTurnsLeftForUnit` — с фильтром по типу; добавлен `findSite`.
- **`static/movement.js`**: недостижимый маршрут не добавляется в черновик.
- **`static/map_render.js`**: `routeCache` больше не сбрасывается в `renderAll` (кэш живёт в рамках хода).
- **`static/state.js`**: убрано мёртвое `_neighborGraph`.

### Тесты

- Убран дубль в `test_battle.py`.
- Добавлены: `test_inherit_tags_not_in_effective_stats`, `test_move_unit_with_null_route`, `test_battle_single_enemy_checks_power_without_target_login`.

## Изменённые файлы (сводка)

| Файл | Что |
|---|---|
| `game/domain/validation_rules.py` | `_check_battle_against`, `check_battle`, удалён `_has_own_city` |
| `game/domain/stats.py` | `resolve_*_stats` убирают `inherit_tags` |
| `game/api/game.py` | дубль `route` убран, `route: null` → `[]`, логирование `try_auto_turn` |
| `game/api/admin.py` | `spawn_mode`, `Literal`/`Field`, `ValueError` → 400, без отдельной записи `config.json` |
| `game/api/errors.py` | маппинг `SessionFinished`/`SessionNotFinished`/`SessionAlreadyArchived` |
| `game/api/app.py` | `login_page.router` внутри `create_app` |
| `game/infrastructure/config.py` | `static_dir` резолвится |
| `game/services/stats_cache.py` | очистка кэша при смене хода |
| `game/services/turn_service.py`, `view_service.py` | `route: null` → `[]`, дубли импортов |
| `game/services/registration_service.py`, `finish_game_service.py`, `archive_service.py`, `scoring_service.py`, `start_placement_service.py` | чистка импортов/дублей |
| `game/rendering/svg_map.py` | стили из `rules` |
| `game/scripts/admin.py` | `set-spawn-mode` без `config.json` |
| `game/static/rules.js` | `defaultUnitRange` |
| `game/static/map_render.js` | теги логистики/врат, `defaultUnitRange`, `routeCache` |
| `game/static/building_menu.js` | тег `logistics_center`, цикл по юнитам |
| `game/static/validation.js` | `defaultUnitRange`, `projection` с `cancel_construction`, `not_with` по черновикам, повторный move, фильтр по типу, `findSite` |
| `game/static/movement.js` | `defaultUnitRange`, недостижимый маршрут |
| `game/static/state.js` | убрано `_neighborGraph` |
| `game/tests/**` | новый тест `inherit_tags`, `route: null`, `check_battle` с одним врагом; убран дубль в `test_battle.py` |

## Известные ограничения

- Дубли тестов в `test_validation_rules.py` и `test_resource_ledger.py` не тронуты (безвредны).
- `available_actions` в `GameViewModel` — мёртвое поле (клиент строит меню сам).
- При достройке здания с `replaces` удаляемые стройки типов из `replaces` не возвращают ресурсы (крайний случай, не менялось).
- `defaultUnitRange` — имя функции осталось историческим (`scoutRange` → `defaultUnitRange`), семантика — range первого `movable`-юнита.
