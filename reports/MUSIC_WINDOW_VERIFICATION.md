# Music companion window verification — 2026-11-16

- Music dock opens an independent 760 × 440 landscape window, clamped to screen.
- The existing 420 × 225 main window and its selected page remain unchanged.
- Native album cover and catalog occupy two columns; narrow displays hide the cover column.
- Hide and native close both hide the window. Reopen reuses its content.
- A visible companion prevents idle backend disposal; playing audio survives hiding.
- Transparent rounded corners verified by image alpha at the outer corner.
- Kazakh, Russian and English render without QML warnings.
- 14 Yandex routing/lifecycle tests passed.
- Frozen executable smoke: loaded=true, warnings=[], camera_off=true.
- Installed executable and three QML files match distribution hashes; restarted process responds.
