# Do AI 0.45.0

- Dashboard and home share the same 420 × 225 logical-pixel shell. Page changes fade out before loading and slide in gently; collapse uses a longer eased transition.
- Media polling has its own 300 ms Qt timer, independent of the general application tick. Volume endpoint reads no longer delay media snapshots.
- Windows media queries time out after three seconds; artwork reads have shorter limits. Failed polls release the loading latch and retry without erasing the last successful snapshot.
- Play and pause buttons submit explicit commands, then wait briefly for Windows to report the resulting state instead of publishing an immediate stale acknowledgement.
- Tests cover poll failure recovery, stale result suppression, track changes, seeking and pause animation. A live Spotify query was compared with the QML state, cover and dimensions.
