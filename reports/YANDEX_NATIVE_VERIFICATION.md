# Native Yandex catalog verification — 2026-11-16

- 12 unit tests passed.
- Synthetic WebEngine checks passed: span/anchor track extraction, playlists,
  stale catalog replacement, media metadata change, pause/resume and seek.
- Compact 420 × 225 layouts passed in kk/ru/en without QML warnings.
- Existing signed-in profile: native home playlist, playlist tracks and search
  results loaded. Selected search track played; seeking to 30 seconds succeeded;
  pause reported false playback. Test playback was muted.
- Offscreen WebEngine renders the desktop site without a visible player window.
- Yandex's full Collection entry requests Plus on this account. The native UI
  reports this restriction; public search and the available liked playlist worked.
- Frozen browser check: ready=true, MP3=probably.
- Frozen UI check: loaded=true, warnings=[], camera_off=true.
- Installed executable and Music.qml hashes match the verified distribution.
  Installed process stayed alive and responding after restart.

Account names, playlist identifiers and raw account-page diagnostics are omitted.
