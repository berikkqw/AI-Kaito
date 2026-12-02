# 0.41 — compact controls

- Tools dashboard reduced from 520×420 to 420×280 logical pixels; Home is 420×185. Removed Home music card and bottom dock. Messenger shortcuts and utilities share an 18-tile dashboard.
- Collapsed music indicator is confined to the tiny capsule; the portrait shifts left for clear separation.
- File drop overlay uses a character-matched vector pouch illustration with soft colors, little hands and a document slot.
- Removed local circular eye warping. Original eye art remains intact; continuous head tracking, mouth deformation, hair and reaction motion remain.
- Media polling, transport and volume jobs have a dedicated two-thread queue, avoiding waits behind AI/voice jobs. Added regression coverage proving a saturated general queue cannot block media.
- Verification: 10 media/dashboard regressions and one worker isolation regression passed; three-language QML and wheel navigation passed. Packaged startup, camera UI, voice, music, commands, messengers, feature pages and exports passed. Compiled code/resources matched. Native Windows/OpenGL facial motion test passed; offscreen software rendering cannot validate shader mouth motion.
- While the user played Spotify, the packaged read-only diagnostic reported playing=true with advancing position and duration. No playback or account settings were changed by tests. Credentials were not accessed.
- 0.41 launched responsive with previous settings retained. Existing 0.38 installer is not this release; use the 0.41 application directory.
