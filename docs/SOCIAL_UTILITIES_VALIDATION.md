# Social panels, translation and alarms — 2026-11-16

The release includes native Telegram conversation rendering, WhatsApp group name
resolution, separate Instagram Direct/story windows, a screen-region translator
and named weekly alarms with plan associations.

Validation:

- 44 related unit tests passed.
- Native QML panels loaded without warnings, including Translator, Alarms and Plans.
- Packaged executable messenger smoke: loaded=true, warnings=[], camera_off=true.
- Signed-in Telegram: six message records extracted from a real conversation;
  a clean isolated profile produced a 300×300 QR window. No outgoing message sent.
- Instagram: eight official story ring canvases and 50 notification records read.
  Video/audio decoding and full live message delivery were not validated.
- Codex translated a synthetic image containing “Hello, world!” into
  “Сәлем, әлем!” and saved the result to the translation journal. Image input
  uses temporary files removed after the request; tool execution is disabled.
- Real Qt mouse drag from a plan to an alarm persisted the association.
- Window checks covered independent positioning, pinning and paired hide/restore.

Translator opens from the dock; it offers a target language and its own local
history. Codex is preferred, with configured eligible agents as fallback.
Alarms open beside the timer controls or from Plans. Alarms support names,
one-shot times, weekdays and a linked plan. They run while Kaito is running and
the computer is awake; they do not wake a sleeping computer or run after exit.

Group name schema follows the installed GoWA v9.8 endpoint:
[OpenAPI](https://github.com/aldinokemal/go-whatsapp-web-multidevice/blob/v9.8.0/docs/openapi.yaml).
Telegram event handling follows its official
[click helper](https://github.com/morethanwords/tweb/blob/master/src/helpers/dom/clickEvent.ts).
