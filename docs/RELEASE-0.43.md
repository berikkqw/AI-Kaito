# 0.43 — seek from the music card

- Drag/click the time slider to seek the displayed external session or a seekable local file. Windows controls are used without Spotify API credentials. Unsupported sessions keep seeking disabled.
- Show the dragged time, keep background polls from moving the held thumb, and issue one request on release. Track/source changes cancel stale drags. Pending position is retained briefly until acknowledgement; rejection falls back to the reported position.
- Convert seconds to Windows 100ns ticks, account for timeline start, clamp within duration, reject nonfinite values. Seeking does not change play/pause state.
- Seven targeted tests and QML mouse-drag/polling checks passed. Real Spotify accepted a three-second test seek; original listening position was restored accounting for elapsed playback. Packaged UI, music, voice, commands, messenger/features/export checks and source parity passed.
