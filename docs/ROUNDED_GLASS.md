# Rounded desktop blur

The 420 × 225 Qt surface retains its two rounded bottom corners. Windows
accent acrylic covered its complete rectangular HWND, ignoring SetWindowRgn.
`ClippedBackdrop` instead owns a small, mouse-transparent, non-activating
Windows Composition host immediately behind that surface.

The host itself has no accent/acrylic backdrop. A Gaussian blur brush samples
the desktop through CreateHostBackdropBrush. CompositionGeometricClip clips
the brush to a rounded rectangle; an inset clip flattens the top edge. Both
clips and the host bounds use physical pixels, including fractional DPI.
Soft/frosted modes use 8/20-pixel standard deviations. There is no screen
capture, image cache, refresh timer, or additional AI model.

The backing is hidden during Qt shell morphs and before theme/blur changes.
It is moved beneath the panel without activating it, hidden when the panel
is hidden, and destroyed on shutdown. Factories and brushes are cached per
mode and released before their effect descriptions. DispatcherQueue shutdown
is pumped on its owning Qt thread.

Windows 11 is required for the clipped host backdrop. If unavailable, Kaito
uses its declared solid material fallback; it does not restore rectangular
accent blur. The compact window size and home-only dock are unchanged.

Dependencies are pinned in requirements.txt and pyproject.toml. Full builds
collect WinRT projection tables in build/island.spec; the incremental build
uses tools/package_composition.py plus the retained repack048.spec helper.

Validation: tests/test_clipped_backdrop.py, tests/test_compact_material.py,
tools/check_clipped_blur.py, tools/check_material_ui.py. The native check
exercises radius changes, visibility, blur toggles and host destruction.
WGC window captures may omit the separate Composition layer, so an actual
desktop visual check is also needed when changing the native material.
