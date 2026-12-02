# Stories, compact chats and movable/pinned windows

Implemented:
- Instagram tray reads actual avatar-ring buttons as well as story anchors.
  Native rounded avatars, notification/Direct/account controls, suppressed home
  feed after tray identification and hidden Reels/Explore navigation links.
- Direct uses 640×440; story/account windows remain 300×400. Native Telegram list
  mirrors currently rendered official-sidebar dialogs after QR linking; selection
  opens the corresponding actual web dialog. This is not an API-wide chat export.
- Saved-profile restoration is lazy when the corresponding main tab is opened.
- WhatsApp's person icon filters contacts with saved names, excluding push-only
  names. Contacts without a previous conversation remain selectable.
- All side windows have pin/hide icons. Social headers, music headers and QR
  borders allow system dragging. Manually placed and pinned windows are excluded
  from automatic layout. Pinned windows survive Kaito hiding/collapsing, not
  process termination. Manually hidden windows remain hidden.

Validation:
- 36 unit tests passed (routing, contact identities, geometry and window lifecycle).
- Real Qt side-window fixture: pin/collapse/restore, manual placement, 640px Direct.
- QML social and music checks: pinning, preserved playback state, no warnings.
- Signed-in source UI: 8 Instagram story avatars, all 8 Image.Ready; 7 Telegram
  rows visible in main Kaito panel; zero QML warnings. Only counts were logged.
- Frozen messenger startup: loaded=true, warnings=[], camera_off=true.

Limitations: video/audio decoding inside Instagram stories was not validated;
Telegram list follows the rendered sidebar, not every archived/server-side dialog.
Telegram QR-only extraction and mark-all-read are separate unfinished features.
WhatsApp saved-contact filtering was validated with synthetic contacts, not by
changing the user's contact book or sending messages/read receipts.
