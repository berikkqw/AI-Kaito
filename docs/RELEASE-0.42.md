# 0.42 — track changes and pause

- External media polling interval is 250ms, with at most one poll in flight on the dedicated media queue. Actual update latency also depends on the source app publishing metadata to Windows.
- Artwork cache keys include source, artist, title, album and track number. Missing/failed artwork is retried on the next poll instead of being cached for 30 seconds. A loading image cannot display the previous cover.
- Track snapshots reset the UI clock. Paused media does not extrapolate the playhead. Music-specific character motion is stopped/reset on pause; ordinary idle breathing remains.
- Nine targeted regression tests passed, covering delayed covers, track changes, paused position, source routing and queue isolation. QML play/pause/resume test passed for the collapsed indicator and character motion. Real Spotify read-only status returned playing=true and valid position/duration. No track was skipped by the verification.
