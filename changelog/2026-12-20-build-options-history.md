# 2026-12-20 — варианты постройки, история ходов, траектории

## Резюме

`build_options` (варианты постройки с `priority`, `replace`, `requires`,
`require_own_object`, `min_builder_level`), псевдо-тег `logistics_zone`,
`option_index` в действии, история ходов (`?turn=N`, снапшоты `map/turn_NNN.json`
и `moves/turn_NNN.json`), траектории перемещений, пометки сноса/замещения, цвет
локации по зданиям и буква по вратам.

## Подробно

### Варианты постройки

- `defaults.json`: у зданий — `build_options`; плоские `cost`/`replaces`/
  `replace_cost`/`min_builder_level`/`buildable_on`/`requires`/`not_with` убраны.
- `domain/validation_rules.py`: `_option_matches`, `select_build_option`;
  `check_build_building` — через выбор варианта; псевдо-тег `logistics_zone`
  в `requires`; `require_own_object` (дефолт `true`); наличие
  `min_builder_level` (даже 0) — требуется юнит с `builder_level ≥ значения`.
- `resource_ledger.action_cost` — стоимость выбранного варианта
  (`option_index` или `select_build_option`).
- `BuildBuildingAction.option_index`; `ConstructionSite.replace_types`/
  `min_builder_level` (фиксируются при заказе); достройка удаляет
  `replace_types` (здания и юниты) с `demolish_refund`; шаг — по
  `cs.min_builder_level`.
- Клиент: `buildOptions`, `optionBaseMatches`, `optionBlockReason`,
  `candidateBuildOptions` (фильтр по `priority`, дедуп по `cost`),
  `selectBuildOptions`; меню — активные варианты и disabled с причиной
  (`no own object`, `builder lvl N required`, `replace target required`,
  `insufficient resources`); `option_index` в действии.
- `logistics_zone_build` удалён (заменён вариантом с `requires:
  ["logistics_zone"]` и `require_own_object: false`).
- `extractor` — `min_builder_level: 0`, `require_own_object: false` (нужен
  любой юнит, не нужно своё здание).

### История ходов и траектории

- `moves/turn_NNN.json` — фактические перемещения (`unit_id`, `owner`,
  `from_location_id`, `to_location_id`, `route`, `from_index`, `to_index`).
- `map/turn_NNN.json` — снапшот карты на ход.
- `GET /game/{id}/view?turn=N` — `build_view(..., turn=N)`; при `turn < current`
  — `map/turn_N.json`, `state/turn_N.json`, `moves/turn_{N-1}.json`,
  `draft=[]`, `is_history=True`, `viewing_turn=N`.
- `GameViewModel.moves` (`MoveView`), `viewing_turn`, `is_history`.
- Клиент: `history_view.js` — переключатель ‹ › / Current в `#turn-info`
  (правая панель); `map_render.js` — траектории от позиции юнита в
  `from`-локации к позиции в `to`-локации (`from_index`/`to_index`);
  `save_turn.js` — скрыт в истории; `interaction.js` — клики игнорируются.

### Пометки сноса и замещения

- `map_render.js`: красный крестик для `demolish` в черновике (клик отменяет —
  `data-cancel-demolish`), оранжевый пунктирный — для зданий, замещаемых
  `build_building` в черновике; `building_menu.js` — «Demolish»/«Cancel
  demolish»; `interaction.js` — обработка клика по крестику.

### Цвет локации и буква

- `LocationView.owner_color` — цвет владельца любого здания (приоритет —
  верфь, иначе первый по букве); `owner_letter`/`gate_color` — по владельцу
  врат (`gate`). Подписи букв у чужих зданий убраны (`svg_map.py`,
  `map_render.js`).

## Изменённые файлы (сводка)

| Файл | Что |
|---|---|
| `game/config/defaults.json` | `build_options`, `logistics_zone`, `require_own_object`, `extractor` min 0 |
| `game/domain/models.py` | `option_index`, `replace_types`, `min_builder_level` |
| `game/domain/validation_rules.py` | `_option_matches`, `select_build_option`, `check_build_building` |
| `game/domain/resource_ledger.py` | `action_cost` по варианту |
| `game/services/turn_service.py` | выбор варианта, `replace_types`, шаг по `min_builder_level`, `moves`/`map` снапшоты |
| `game/services/view_service.py` | история, `moves`, `owner_color`/`owner_letter`/`gate_color` |
| `game/rendering/view_model.py` | `MoveView`, `gate_color`, `option_index` |
| `game/rendering/svg_map.py` | цвет/буква, без подписей чужих зданий |
| `game/api/game.py` | `?turn=N`, `option_index`/`target_*` |
| `game/static/*` | `build_options` в меню, история, траектории, крестики, цвета |
| `game/tests/**` | тесты вариантов, истории, траекторий |
| `Теги.md`, `Механики.md`, `ARCHITECTURE.md` | документация |

## Известные ограничения

- `priority` — только UI; сервер при `option_index` проверяет вариант, без
  `option_index` берёт первый подходящий по порядку.
- История доступна для сессий, где есть `map/turn_N.json`/`moves/turn_N.json`
  (новые сессии); для старых — откат к `map.json`.
- `demolish_refund` задан только у `logistics_hub` (`{"metal": 1}`).
