# 2026-12-20 — строители, демонтаж, группы тегов, логистическая зона, демо-мир

## Резюме

Группы тегов (`tag_groups`), юниты в `requires`/`not_with`/`replaces`, демонтаж
(`DemolishAction`) и `demolish_refund`, тег `logistics_zone_build`, уровень
строителя (`builder_level`/`min_builder_level`), юнит `worker`, слияние
окружностей при превью логистики, команда `demo`, цвета юнитов/зданий из
конфига на клиенте.

## Подробно

### Группы тегов

- `defaults.json`: `tag_groups` (например, `logistics: [logistics_center, gate]`).
- `domain/tags.py`: `expand_names(names, groups)`.
- Разворачиваются в `check_build_building` (`buildable_on`/`requires`/`not_with`),
  `action_cost`/`_advance_building_sites` (`replaces`), клиентских
  `buildableOn`/`canBuildAt`/`costForAt`. `rules.tag_groups` отдаётся клиенту.

### Юниты в `requires`/`not_with`/`replaces`

- `requires`/`not_with` уже смотрели и здания, и юнитов (`_has_own_type`).
- `replaces` теперь учитывает и юнитов: `action_cost(..., location_units)`,
  `_advance_building_sites` удаляет замещаемых зданий **и** юнитов, отмена
  стройки — с учётом юнитов, клиентский `costForAt` — тоже.

### Демонтаж и компенсация

- `DemolishAction(target_kind, target_id)`; `check_demolish`; обработка в
  `_construction_phase` с возвратом `demolish_refund` владельцу.
- `demolish_refund` у зданий/юнитов; при замещении — возврат за удаляемое.
- Отмена стройки (`CancelConstructionAction`) — в любой ход, возврат по
  `demolish_refund` (а не по полной стоимости) — закрывает дюп.
- Клиент: пункты «Demolish …» в меню локации, `refundTitle` в подсказках
  (в т.ч. для отмены стройки), `projection()` учитывает `demolish_refund`.

### Тег `logistics_zone_build`

- Здание с этим тегом можно строить в логистической зоне (`in_zone`) без своего
  объекта. `LocationView.logistics_in_zone` + `to_dict`; клиентский `canBuildAt`
  учитывает тег. В конфиге — у `logistics_hub`.

### Уровень строителя

- `builder_level` у юнитов, `min_builder_level` у зданий (0 — не требуется).
- `check_build_building` требует строителя при заказе; `_advance_building_sites`
  — на каждом шаге (без строителя шаг не делается).
- Клиент: `hasBuilderAt` в `canBuildAt`; `leavesOrphanConstruction` +
  `confirm` при перемещении последнего подходящего строителя.
- Новый юнит `worker` (`builder_level: 2`, низкие боевые характеристики);
  `city.min_builder_level: 2`; `worker: 1` в `start_loadout.units`.

### Логистика: слияние окружностей при превью

- В `drawLogisticsContours` превью-центр добавляется в `centers`, пересчитываются
  `componentsOf`/`r2Groups` — R1/R2 сливаются в общие фигуры; акцент — тонкий
  пунктирный R1 вокруг превью.

### Демо-мир

- `scripts/admin.py`: `demo [--id demo]` — сессия с дефолтными настройками и
  регистрацией `bob`/`pw`.

### Цвета из конфига

- `map_render.js`: `unitRender`/`buildingRender` берут `render.color` из `rules`
  (а не хардкод `#1e90ff`/`#2e8b57`); чужие — с `fill-opacity`.

### Прочее

- `view_service`: `cancellable` — для любого своего сайта; `logistics_in_zone`.
- `RulesView.tag_groups`; `DraftActionView.target_kind`/`target_id`.
- `api/game.py`, `turn_service`, `view_service`: парсинг `demolish`.
- `save_turn.js`: `demolish` в `normalizeForServer`.
- Тесты: `test_logistics_zone_build_tag_allows_without_own_object`,
  `test_min_builder_level_blocks_step`, `test_demolish_refund_on_replacement`,
  `test_demolish_requires_owner`, `test_demolish_building_returns_refund`,
  `test_worker_can_advance_city_scout_cannot`; в старые тесты города добавлен
  `worker`.

## Изменённые файлы (сводка)

| Файл | Что |
|---|---|
| `game/config/defaults.json` | `tag_groups`, `worker`, `builder_level`, `min_builder_level`, `demolish_refund`, тег `logistics_zone_build` |
| `game/domain/tags.py` | `expand_names`, `TAG_LOGISTICS_ZONE_BUILD` |
| `game/domain/models.py` | `DemolishAction` |
| `game/domain/validation_rules.py` | группы, `min_builder_level`, `logistics_zone_build`, `check_demolish`, отмена в любой ход |
| `game/domain/resource_ledger.py` | `action_cost(..., location_units)`, группы |
| `game/services/turn_service.py` | `_advance_building_sites` (строитель, `replaces` с юнитами, `demolish_refund`), `DemolishAction`, отмена по `demolish_refund` |
| `game/services/order_validation_service.py` | `check_demolish` |
| `game/services/view_service.py` | `logistics_in_zone`, `cancellable`, `tag_groups`, `demolish` |
| `game/rendering/view_model.py` | `RulesView.tag_groups`, `LocationView.logistics_in_zone`, `DraftActionView.target_*` |
| `game/api/game.py` | `DraftActionIn.target_*`, `demolish` |
| `game/scripts/admin.py` | `demo` |
| `game/static/rules.js` | `expandNames`, `unitRender`, `buildingRender`, `buildableOn` |
| `game/static/validation.js` | `hasBuilderAt`, `leavesOrphanConstruction`, `canBuildAt` (строитель, зона, стройка), `projection` (демонтаж), `costForAt` (юниты) |
| `game/static/movement.js` | предупреждение о потере строителя |
| `game/static/building_menu.js` | демонтаж, `refundTitle`, производство по всем юнитам |
| `game/static/map_render.js` | слияние превью логистики, цвета из `rules` |
| `game/static/save_turn.js` | `demolish` |
| `game/tests/**` | новые тесты; `worker` в старых тестах города |

## Известные ограничения

- `demolish_refund` задан только у `logistics_hub` (`{"metal": 1}`); у остальных
  возврат 0 (подсказка показывает «0»).
- `min_builder_level`/`builder_level` по умолчанию 0; механика включена для
  `city` (2) и `worker` (2).
- Демонтаж юнита — через меню локации (клик по юниту начинает перемещение).
