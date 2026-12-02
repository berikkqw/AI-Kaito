# Screen region / dock validation — 2026-11-16

- 14 tests passed: region drag in both directions, normalized coordinates at
  1×/2×, small-click rejection, Escape cancellation, restoration of the main
  window, crop-only payload, release of the full screenshot, Claude structured
  image input and read-only analysis, existing compact material behavior.
- `check_region_dock.py`: hover scaling and neighboring icons, reset on pointer
  exit, reduced motion, three localized screen-help layouts; no QML warnings.
- `check_material_ui.py`: home/settings/quick panel/appearance in three languages,
  Binance layouts, compact window transitions and rounded native mask passed.
- Live Claude account test sent only a generated image reading `17 + 25 = ?`.
  Claude returned `42`. Initial sandboxed network attempt timed out; the same
  request with network access succeeded. No personal screen was uploaded.
- Repacked executable smoke: exit 0, loaded true, QML warnings empty, camera off,
  glass backend `clipped-composition`, mode 2.
- Updated 11 application files in the existing per-user installation and launched
  `AppData/Local/Programs/DoAI/DoAI.exe`; process remained alive and responsive.
  User settings/accounts were not replaced. Build/test scratch data was removed
  after validation; reusable build and check helpers are retained.
