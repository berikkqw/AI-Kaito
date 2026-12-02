# Yandex Music

Music.qml renders search results, playlist contents, covers and playback controls
as native Kaito widgets in a rounded landscape companion window (600 × 315,
clamped to the available screen). The main 420 × 225 interface remains unchanged.
The music dock opens the companion beside the main window, or below it when
horizontal space is insufficient. Hide and the window close action only hide
the companion; playback continues. Reopening preserves the loaded content.
The official browser itself is never displayed. The official player runs in an offscreen Qt WebEngine view
with a desktop viewport; hiding an uninitialized view previously caused Yandex
to render an incomplete mobile layout. WA_DontShowOnScreen allows layout without
putting a browser window on the desktop.

The adapter reads visible catalog entries and invokes the site's actual play
buttons. Desktop cover containers wrap a button; clicking the container alone
does not start playback. Search cards may use spans rather than track links.
Only entries supplied by the current page can be selected. Catalog selectors
can require maintenance when Yandex changes its website.

Existing login cookies remain in the user's DoAI data directory under
browser/yandex-music, outside all releases. Never package or clean that folder.
This native view reuses the existing signed-in profile; it does not implement a
new native Yandex ID sign-in form. Yandex subscription restrictions remain in
force. An explicit collection subscription prompt is surfaced in the native UI.

The browser loads on demand. Loaded catalog/track sessions are retained while hidden, including paused tracks.
Only an empty inactive player may be released after 30 seconds. Returning to the music tab does not reload an active player.
HTTP cache is in memory, bounded to 32 MiB, with blank-page recovery. Media Session
and HTML media provide metadata, pause/resume, next/previous and seeking. Playing
external Windows media sessions retain priority; local files remain available.

Build resources are collected by tools/package_yandex.py and the retained
incremental resource helper. DoAI.exe --yandex-smoke-test checks the frozen
WebEngine locally. tools/check_yandex_player.py checks catalog extraction,
synthetic playback, seeking and metadata changes without using an account.
tools/check_region_dock.py verifies compact layouts in Kazakh, Russian and English.

`tools/check_music_window.py` verifies separate geometry, unchanged main page,
hide/reopen and close-to-hide behavior without opening an account.

The Yandex pane uses dedicated Yandex media properties and controls; another
playing Windows application cannot redirect its play/pause buttons. Fresh
MediaSession positions are tagged with the track key to avoid discarding a new
track timeline on the first metadata poll. Playlist navigation clicks the
existing official link, preserving the player and regional session.
The main home card shows the current song and opens the companion when clicked.
Opening fades/scales in over 220 ms; hiding fades out over 150 ms. Reduced motion
disables these effects.
## Background work reduction

Hidden music windows no longer poll the full catalog. Visible catalogs update at
most once per two seconds; media checks run every 1 second visible or 1.5 seconds
hidden. After 30 seconds hidden and paused, the WebEngine page freezes and polling
stops. Reopening or a playback command thaws the same page, preserving catalog,
track and position. Active playback is never frozen. The HTTP cache is 8 MiB and
the offscreen viewport is 1024 × 640. Obsolete hidden browser toolbar widgets were
removed. Renderer termination triggers at most one recovery reload.

The dock music action toggles the companion. It expands the main Kaito panel
before placement and prevents automatic collapse while the companion is visible.
Play with no selected track selects the first track in the current list.
Subscription restrictions remain controlled by Yandex.

## Codec compatibility and immediate metadata

The official player may request HE-AAC even though this bundled WebEngine cannot
decode AAC. CODEC_HOOK limits the player's specific codec-list serialization to
MP3 on AAC-incapable builds, before its own signing step. The native UI continues
to use the official player and account authorization. This fixed the original
liked track and another search track; their failure was previously misattributed
to a Plus offer. Generic marketing text is no longer considered a playback denial.

MediaSession setters publish metadata and playback changes immediately. Home
shows the current artwork and title; pause stops the character music motion.
See reports/YANDEX_CODEC_AND_HOME_SYNC.md for verified results and limits.
