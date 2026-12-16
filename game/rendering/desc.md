# rendering/desc.md

Серверный рендеринг: `GameViewModel` → HTML/SVG.

## Файлы

- **view_model.py** — dataclass'ы view-модели, включая `owner_login` у зданий/юнитов, `target_login` у `DraftActionView`, `unit_power`/`building_power` в `RulesView`. `to_dict()` для HTML и JSON.
- **svg_map.py** — SVG-карта: цветные кружки по типу локации (`★`, `●`, `◆`), обводка по владельцу верфи, здания, юниты, стройки, буквы владельцев, отступы `PAD`.
- **resource_panel.py** — панель ресурсов (три числа).
- **action_menu.py** — запасное меню действий (не выводится на страницу).
- **page.py** — HTML-страница: SVG, панель ресурсов, номер хода, кнопка «Save turn», контекстное меню, встроенный JSON view-модели, `/static/client.js`.
