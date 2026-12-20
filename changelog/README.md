# Журнал обновлений Cosmic Clusters

Детализированная история значимых обновлений проекта.

## Схема именования

- `YYYY-MM-DD-<slug>.md` — значимое обновление.
- `YYYY-MM-DD-fix.md`, `YYYY-MM-DD-fix-2.md`, ... — малые правки в тот же день.

В каждом файле:
1. **Резюме** — одна-две строки.
2. **Подробно** — внутренняя логика: что и почему, без привязки к строкам кода.

## Обновления

- [2026-12-18 — map & logistics & performance](2026-12-18-map-logistics-performance.md) — перетаскивание/зум карты, логистика (R1/R2, врата), производительность `available_actions`, маршруты юнитов.
- [2026-12-19 — конфиг, overrides, теги, динамические ресурсы/локации](2026-12-19-config-and-cleanup.md) — движок вокруг конфига: `defaults.json`, overrides, теги, динамические ресурсы и локации, клиент на новой структуре.
- [2026-12-19 — замещение зданий, маршрут перемещения, версия карты](2026-12-19-replacement-and-route.md) — `replaces`/`replace_cost`, `route` в `move_unit`, `map_version`, кэш графа соседства.
- [2026-12-20 — фикс-патч: хардкод → теги/конфиг, баги](2026-12-20-config-followup.md) — теги вместо имён типов на клиенте, `defaultUnitRange`, `check_battle` с одним врагом, `route: null`, `spawn_mode`, `inherit_tags`, `svg_map` из `rules`, чистка импортов.
- [2026-12-20 — строители, демонтаж, группы тегов, логистическая зона, демо-мир](2026-12-20-builders-demolish-tags.md) — `tag_groups`, юниты в `replaces`, `DemolishAction`/`demolish_refund`, `logistics_zone_build`, `builder_level`/`min_builder_level`, `worker`, слияние превью логистики, `demo`, цвета из конфига.
- [2026-12-20 — варианты постройки, история ходов, траектории](2026-12-20-build-options-history.md) — `build_options`/`option_index`/`priority`, псевдо-тег `logistics_zone`, `require_own_object`, история ходов (`?turn=N`, `moves/turn_NNN.json`, `map/turn_NNN.json`), траектории, пометки сноса, цвет локации по зданиям/вратам.
