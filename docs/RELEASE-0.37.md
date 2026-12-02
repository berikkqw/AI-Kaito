# 0.37.0 release checks

- Local music is the default; Spotify login is no longer offered by Music.
- Icons and provider logos use SVG sources sized to physical display pixels.
- Each character can retain an independent system, natural male/female, or custom voice sample.
- Online speech consent remains required; absent custom runtime is reported rather than hidden.
- The obsolete root build.ps1 and build/doai.spec were archived locally under artifacts/legacy-build; the supported build is build/island.ps1.
- Historical notes moved out of the main README. Source packaging excludes account data and runtime output.

Validation: full regression run 748 passed and two outdated speech mocks failed; the mocks were updated to provide installed voices. All 57 affected voice/controller tests then passed (751 distinct passing tests across the full and targeted runs). The additional character-import regression passed with all eight clone-voice tests. Three-language QML rendering passed without warnings at 100% and 150% scaling. Packaged EXE source parity, startup, camera UI, voice, local music, command routing, messenger UI/adapters, ten feature panels and four export formats passed. No real messages were sent.

Not claimed: live account login for Instagram/WhatsApp/Telegram, public Spotify streaming, unrestricted iPhone access, or official anime actor voices. Service limitations and existing permission prompts remain. Public artwork redistribution requires a separate rights review; the source pack includes the user's chosen character assets and existing third-party notices.

Packaged custom voice synthesis, muted playback and cancellation passed on retry. The first cold run exceeded its 90-second bound; model initialization on this machine can be slow under memory pressure. Local base-model diagnostic completed in about 22 seconds. Main 0.37 was launched and confirmed responsive with existing user preferences preserved.
