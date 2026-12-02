# Paired visibility and playback state — 2026-11-16

- Collapsing/hiding Kaito hides the open music companion without issuing pause,
  close-player, navigation or playlist-reset commands.
- Expanding Kaito restores an automatically hidden companion. Manually hiding
  the companion clears restoration intent, so it remains hidden.
- Hovering either surface keeps the pair open; leaving both permits collapse.
- Native UI tests verified collapse/restore, retained track/list, manual hiding,
  right-side portrait placement and no QML warnings.
- Yandex metadata with no loaded duration is not treated as active playback.
  Mirrored Windows sessions from Kaito/QtWebEngine cannot override this state.
  The home card labels a retained non-playing track as paused.
- 18 unit tests passed. Frozen executable startup passed without QML warnings.
