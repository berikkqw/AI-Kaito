# Do AI 0.21 — in-island messaging

Run `dist/messengers-021/DoAI/DoAI.exe` after fully quitting older builds. Keep the whole folder. Messages is available through + and the dock.

WhatsApp, Telegram and Instagram open directly inside the floating panel. Select a service, sign in yourself, choose the recipient and type into the service's own composer. Send using its Send button or its configured Enter behavior. The recipient and conversation remain visible. No separate service window is opened and no AI sends messages automatically.

The panel expands for readable chats and QR login. Hiding or switching tabs preserves live web pages and drafts. Enabled services restore at startup; each uses separate persistent cookies/storage under DoAI/messengers. The close button stops that service's background page; it does not log the account out. Use the service's own logout to unlink the account.

Web notifications become title/body cards in the panel. Select a card to invoke that exact notification's chat handler within its service. Contents and callback references stay in memory, capped at 100, and are never sent to an AI model. The service controls whether web notifications are produced; muted chats, browser restrictions or an expired login can prevent delivery. Do AI must stay running. Camera, microphone and downloads inside these chat pages are not enabled by this release; text replies are supported. No security or authentication restriction is bypassed.

This is the service's actual web chat embedded in the panel, not a reimplementation of its private messaging API. Site layouts differ from the reference picture. Native compact conversation bubbles, group-mention filtering and unified full conversation history are not implemented.

Validation: three profile/session routes and bounded notification state tested without real accounts; local HTML fixture verified typing/sending and hiding/reopening with the same web view; all QML pages checked. Real authenticated delivery requires the user's login and remains unverified. No test messages were sent to anyone.

Qt profile API: https://doc.qt.io/qt-6/qml-qtwebengine-webengineprofile.html
