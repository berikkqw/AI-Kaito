# Compact music and playback verification — 2026-11-16

- Companion reduced to 600 × 315 (twice main-window area), rounded transparent corners.
- Open fade/scale 220 ms; hide fade 150 ms; reduced-motion skips animations.
- Main home card displays current title and opens the companion on click.
- 16 unit tests passed, including direct Yandex routing with another app playing,
  loaded paused-session retention, and reopening without URL reload.
- Synthetic WebEngine: fresh timeline, stale metadata, pause/seek and catalog checks passed.
- Three-language companion rendering, transparent corners and hide/reopen passed.
- Signed-in live search track played (duration 232 seconds). Hiding kept playback;
  reopening kept the same view, URL, track and catalog. Paused state also survived.
- The user's liked track was blocked by Yandex's Plus subscription prompt. The
  native UI now displays that requirement; no subscription bypass is attempted.
- Frozen executable loaded with no QML warnings. Installed hashes match current
  distribution. Main installed process restarted and responds.
