# Do AI 0.29 — native compact messaging

Run `dist/companion-029/DoAI/DoAI.exe`; keep its entire folder. WhatsApp, Telegram and Instagram have separate vector dock icons (also available under +) and brand-colored compact panels. The native Qt panel has a mascot, conversation list, incoming/outgoing bubbles and a text composer. Enter or the arrow sends to the currently displayed recipient. No browser page is embedded. An explicit Instagram verification button can open its official login page. Messages remain outside AI prompts unless you explicitly request the existing messenger briefing.

## Connect

- WhatsApp: Connect → scan QR from Linked devices on your phone. Bundled GOWA v9.8.0 is an unofficial native gateway, checked against its published SHA-256. It runs only on loopback with random Basic Auth, without its web UI or automatic media downloads. No external gateway is required.
- Telegram: create your own API ID/hash at https://my.telegram.org (Telegram's developer registration), enter those and your phone in Do AI, then the Telegram verification code and optional 2FA password. Telethon uses Telegram's API, not a bot or a web page.
- Instagram personal account: enter username/password inside Do AI. The instagrapi connection is unofficial/experimental: Instagram can reject it or require verification in its own app. For 2FA, enter the requested code; the pending password is kept only in memory for that retry. Use Retry after completing a challenge in the official app. Authentication, challenge, network and rate-limit errors are distinct. Security challenges are not solved or bypassed by Do AI. Official professional-account API support is not used for personal accounts.

Telegram and Instagram sessions/API credentials are protected with Windows DPAPI and a current-user file ACL. Login passwords and codes are not written to configuration. GOWA maintains its own session and synchronized message database under the current user's DoAI/messenger-native/whatsapp folder. Disconnect stops the local connection; use the service's Devices/security settings to revoke the server-side session. WhatsApp's local session remains available for reconnection. The unused older WebEngine profiles are not migrated or opened.

## Behavior and limits

Network work runs on a separate serial worker for each service. Telegram/WhatsApp refresh approximately every 6 seconds, Instagram every 45 seconds, plus request time. This is polling, not guaranteed instant push. Dock dots indicate unread activity. WhatsApp unread activity is counted locally from chat changes after connection, not an exact server-side unread count; its list preview currently shows latest activity time. Opening a chat does not claim to mark it read on every remote service.

WhatsApp resolves direct chats through the saved contact list (full name before display name/phone), with a refreshable cache. Groups retain their group name. If a contact was never synchronized, the available display name/number remains visible.

Up to 30 recent chats (25 Instagram) and 40 recent messages per opened chat are loaded; Telegram uses its normal dialogs cache for recipient resolution. Text replies only, up to 4000 characters. Attachments, media playback, full pagination, group mention filtering and OS notification toasts are not implemented. Instagram's filters and service limits still apply.

A send is never automatically retried by Do AI. If delivery is uncertain the draft remains and an error asks you to refresh before retrying; this prevents blindly duplicating a message. Switching services cannot redirect an already submitted reply. Hiding the panel preserves the selected chat and draft; choosing another chat clears that chat's draft. Do AI in-memory conversation contents clear at exit; the GOWA synchronized history database persists locally.

## Validation

Native QML pages/rendering, actual keyboard Enter against a fake local adapter, exact-recipient and duplicate-send protection, failure/draft preservation and the bundled gateway's authenticated device/status endpoints were tested. No real account was logged in and no real message was sent. Real authentication and delivery remain unverified until the owner connects each account. Unofficial WhatsApp/Instagram compatibility can change independently of Do AI.

Primary references: https://github.com/aldinokemal/go-whatsapp-web-multidevice ; https://docs.telethon.dev/en/stable/basic/signing-in.html ; https://github.com/subzeroid/instagrapi . License notices and pinned gateway hashes are included under licenses/.
