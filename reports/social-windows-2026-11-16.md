# Independent service windows

- Instagram, Telegram Web and WhatsApp Web now have lazy independent 300×400
  browser windows. Opening a different service keeps existing pages and sessions.
- Music is no longer concealed by social windows. A layout coordinator places
  visible windows to the right and left, with additional rows when needed. Kaito
  itself is not moved. Limited desktop space may require overlapping windows.
- Collapsing/minimizing Kaito hides open social windows and restores those same
  pages. A manually hidden window stays hidden. Social pages freeze while hidden;
  Yandex playback remains governed by the existing music service.
- Native WhatsApp QR is a rounded 300×300 window with independent image state,
  so switching the main tab does not clear it. It follows Kaito hide/restore.

Validation: 6 unit tests passed; real Qt browser-window fixture passed with three
simultaneous pages and music; native QML social/QR and music lifecycle checks
passed without warnings. Packaged messenger smoke returned loaded=true,
warnings=[], camera_off=true. Tests used isolated data and synthetic content.

Not verified with an account: Instagram stories, messages/contacts, service
authentication. This window update does not implement a native Telegram Web
chat bridge, mark-all-read, or QR-only extraction from Telegram Web.
