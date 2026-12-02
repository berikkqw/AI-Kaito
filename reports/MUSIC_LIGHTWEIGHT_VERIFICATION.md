# Lightweight music player verification — 2026-11-16

- 17 unit tests passed, including first-visible-track playback and dedicated routing.
- Local browser tests: metadata, seeking, catalog, paused-page freeze and thaw passed.
- Native popup toggle, positioning, hide/reopen and rounded corners passed.
- Existing signed-in account: available search track played, hiding preserved audio,
  pausing and hiding froze the backend, reopening restored track and list.
- The screenshot's liked track requires Yandex Plus; that service restriction is
  retained and shown explicitly, not represented as a fixed playback bug.
- Catalog polling is skipped while hidden, limited while visible; media checks
  are slower in the background. Hidden paused pages stop their polling entirely.
- HTTP cache reduced from 32 to 8 MiB, viewport from 1280x800 to 1024x640.
  Removed unused hidden toolbar widgets; no unrelated features/settings removed.
- Frozen executable smoke passed without QML warnings. Installed files hash-match
  release and main process restarted/responds.
- Observed old process working set was 433 MiB and new startup working set 552 MiB.
  These are different lifecycle states, not evidence of reduced total memory.
  No total RAM reduction or elimination of all system freezes is claimed.
