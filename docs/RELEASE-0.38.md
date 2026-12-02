# 0.38 verification

- Full suite: 754 passed. Three additional dashboard regressions passed, for 757 distinct passing tests, including routing controls to the displayed media session.
- All new panels rendered without QML warnings in Kazakh, Russian and English.
- Read-only Binance signature, precise balances, unavailable prices, endpoint allowlist and secret-free snapshots tested with synthetic data. No real Binance account was accessed.
- Media controls require the source app to expose a Windows media session. No Spotify API credentials are required for system transport controls. Named tracks are searched locally; system transport cannot search Spotify/Telegram catalogues.
- Software rendering now has a visible portrait fallback; hardware rendering retains the animated face shader.
- Installer compilation and packaged smoke results are recorded under local .test-data. The application's installer is not code-signed.

Packaged startup, camera UI, voice routing, local music, direct commands, messenger UI/adapters, ten feature panels and document exports passed. Compiled source/resources matched. The real Windows media-session reader returned an available session; no playback was changed. Release 0.38 was started and confirmed responsive with settings preserved.
