# 0.48.0

- Centered compact music transport controls with equal flexible spacing.
- Added saved microphone selection in voice settings and a refresh action.
- Wake listening, automatic commands, dictation and speech interruption share the selected input. Device matching uses host API plus device name, rather than unstable enumeration index. Disconnected selection raises an error instead of silently capturing another input.
- Existing local speech activity and playback echo filtering retained. No speaker enrollment added.
- Restored the second anime logo for EXE and desktop shortcut.

Validation: 20 focused tests; three-language QML rendering including settings and music panel; packaged smoke tests. Live headset recognition and room acoustics require user testing. Installer and source archive rebuilt with these fixes.

Microphone refresh now reinitializes the audio device backend only after all active input streams close; regression tests cover refresh during capture and cache invalidation.
