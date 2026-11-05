# 0.40 — media responsiveness

- Artwork is cached per session/track for 30 seconds; only a 96px thumbnail is decoded for the music card. No lyrics integration.
- Volume updates are debounced at 80ms and serialized with last-value-wins behavior. Background polling does not replace a pending volume change; the slider is not rebound while held.
- Transport commands are serialized. A poll started before a play/pause/skip command cannot overwrite its result. Buttons are disabled while an external transport request is in flight.
- Removed nested asynchronous page incubation; the outer page loader remains asynchronous. Three-language panel rendering and wheel/chat navigation checks passed without QML warnings.
- Ten targeted media/voice-routing/dashboard tests passed, including stale poll protection and coalesced volume changes. Real Windows read-only media query succeeded; cached query measured 11ms in one local sample. This is not a frame-rate or universal latency guarantee.
- External playback still depends on Windows media-session support from the source application. No account tokens, playback actions or Binance account access were used in verification.
