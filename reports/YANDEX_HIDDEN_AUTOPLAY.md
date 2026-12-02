# Hidden Yandex playlist playback — 2026-11-16

Fixed the idle-freeze timer around playlist transitions. Hiding active playback
does not schedule a freeze. A loading gap starts a fresh 30-second grace period;
the next playing event cancels it. Explicit pause still permits resource saving.
The official Yandex player owns playlist order and automatic advancement; no
second next-track scheduler was added.

Validation: 20 Yandex unit tests passed, including a playing → loading → playing
regression. Rebuilt EXE smoke test loaded successfully with no QML warnings.
Real signed-in, muted playback verified a natural ending from The Winner Takes
It All to Happy New Year in the ABBA playlist while the panel was hidden and
the page remained unfrozen. Test seeks near the end, never presses Next.

Opt-in reproduction: tools/check_yandex_autoplay_live.py. Close Kaito first to
release its browser profile. The script uses the existing account, pauses on
exit, and needs network access. Initial attempts at the second transition sought
before the newly selected stream settled; those attempts do not prove a second
successful transition. Playlist loading was intermittent during repeated runs.
