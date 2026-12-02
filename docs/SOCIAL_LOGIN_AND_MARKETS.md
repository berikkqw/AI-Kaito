# Social sign-in and market prices

Instagram opens its official sign-in form in a Kaito side window. Passwords and
verification codes are entered on Instagram itself; Kaito does not read them.
The browser keeps its own persistent session. The compact Instagram panel reads
story links and story buttons with avatar rings from the rendered home feed.
Clicking an avatar opens the actual story control. Home-feed posts are hidden
after identifying the story carousel. The compact header retains notifications,
Direct and account access. Direct uses a separate 420×300 window, stories a
280×460 window, and login a 300×400 window. The windows share the Instagram
session. Side headers contain only pin and hide controls. Story rings use the
official rendered canvas, retaining seen/unseen and close-friends styling.
The signed-in account was checked: eight stories and eight ready avatar images
appeared in Kaito itself. Story video/audio decoding is not validated by that check.

Telegram's **Sign in with QR** opens the official Telegram Web client, without
asking for an API ID/hash. Scan from Telegram → Settings → Devices. Contacts and
conversations are mirrored from the rendered official sidebar into Kaito's main
list after linking; selecting a row shows messages and a reply composer inside
Kaito. Only the QR opens separately, in a 300×300 window. More loads further
rendered dialogs, not a full account export. Seven
chat rows were verified in the signed-in account's main Kaito panel. The existing native
API connection remains under the settings icon; it uses a separate session.

WhatsApp's native QR opens a rounded 300×300 window. Scan through
WhatsApp → Linked devices → Link a device. Expired QR codes are requested again;
refreshing a code does not repeatedly reopen a window the user closed. Saved
contacts are merged with chats (up to 500 rows). A person icon filters saved
contacts; push names alone do not qualify as saved names. Distinct JID namespaces remain
separate, and contacts without history open as empty conversations. The full-view
button also opens official WhatsApp Web, whose real QR was verified to render.

Each official social browser is created on demand in its own 300×400 window.
Switching services preserves the existing page instead of destroying it. Hidden
social pages are frozen/muted; cookies stay in separate persistent profiles under
DoAI/browser/social-*. Music keeps its existing playback lifecycle. Opening a
social service no longer hides music. Windows occupy right/left columns beside
Kaito and stack in available space, staying on the current monitor. On very small
screens overlap is possible. Hiding/minimizing Kaito hides the open social and QR
windows and restores them when Kaito returns. Individually hidden windows remain
hidden. Pinning a window keeps it visible when Kaito collapses or hides. Dragging
its header opts that window out of automatic placement. Music and native QR
have matching pin/drag controls; hide controls are icons with tooltips. Pinning
does not keep a window alive after the application process exits.
Native WhatsApp QR state survives switching main tabs. Telegram QR is extracted
from its official page into the native square. No outgoing message was sent
during testing; live delivery from the new Telegram composer remains unverified.
WhatsApp group names resolve from the GoWA groups endpoint and are cached for
five minutes, keeping previously known names if refresh fails.

Binance opens on public prices by default: BTC, ETH, BNB, SOL, XRP and DOGE,
logos, USDT quotes, 24-hour percentage changes and update time. Symbols can be
added and are saved only after a successful quote request. Refreshes run once
per minute while the Binance page is visible. The person icon switches to the
existing read-only Spot/Futures account view; account keys are not used for public
prices. Failed updates retain the last prices and show an error/time rather than
inventing a fresh quote.

## Validation

- 33 local tests passed, including URL boundaries, public quotes, contact identity,
  empty chat handling, exact-recipient messaging safeguards and QR renewal.
- Native QML checks: main messenger views, large QR side window and market logos;
  no warnings. Packaged messenger startup also loaded with no QML warnings.
- Isolated live browser checks: official Instagram form loaded; Telegram and
  WhatsApp generated visible QR codes. No accounts were linked in these tests.
- Two live Binance requests returned all six default quotes, with changing prices.
- Signed-in Instagram tray and Telegram main-list rendering were subsequently
  checked: eight avatar images ready, seven Telegram rows, zero QML warnings.
  WhatsApp saved-contact selection is covered with synthetic contact/JID tests.
- Independent-window update: six boundary/lifecycle/placement unit tests;
  real Qt checks of three persistent browser pages alongside music; native QML
  QR tab-switch, collapse/restore and explicit-hide checks; music lifecycle check.
  These use synthetic pages/data and do not establish authenticated service behavior.

## Sources

Public quote fields follow [Binance market data documentation](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market).
Coin SVGs come from [cryptocurrency-icons](https://github.com/spothq/cryptocurrency-icons),
with its CC0 license retained in CRYPTOCURRENCY_ICONS_LICENSE.md and the release.
Login pages are [Instagram](https://www.instagram.com/), [Telegram Web](https://web.telegram.org/k/)
and [WhatsApp Web](https://web.whatsapp.com/).
