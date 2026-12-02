# 0.49.0

Interface revision. No changes to voice, AI providers, messengers or stored data.

## Fixed

- Workspace: the close button called an action that does not exist and did nothing. It now returns to chat.
- Permissions, Inbox pending requests and the hook confirmation showed an icon-only "more" glyph instead of their label.
- Clipboard: pin, translate, fix text and clear all shared one generic icon. Each has its own icon.
- Tool panel, chat agent selector and workspace tooltips displayed raw keys (`phone`, `binance`, `volume_panel`, `agents`, `routines`).
- Library seek and volume sliders, and the volume page slider, no longer jump back while being dragged.
- Home: the assistant name was elided at half of the available width.

## Changed

- Sessions tab: the selected agent session is shown as a terminal-style window with agent and project in the title bar, live status, the current action, line counts and the diff. Empty state explains how to start a session.
- One thin monochrome scrollbar (`SlimScrollBar.qml`) for all lists.
- Rounded check boxes, camera selector and download progress bar replace the remaining stock controls.
- Volume page redesigned as a card with a large readout.
- Tool tiles animate on hover; clipboard, inbox and Binance rows share one outline and hover treatment.

## Build

`build_update.bat` in the project root builds the installer from the dependencies already stored in the project
(`.deps`, `.builddeps`, `models`) without downloads, runs `tools/check_release_ui.py` first, and writes
`publish/DoAI-0.49.0-Setup.exe` with its SHA-256 file. Python 3.12 is required.

Validation: static cross-checks of actions, translation keys, icon names and component references.
The QML was not executed before this release was prepared; the interface check in the build script is the first run.
