# Current build: 0.49.0 — Claude Code

Claude Code is the default agent. Its native terminal uses the selected Sonnet/Opus/Haiku model, project folder, account skills/plugins and standard permissions. The Claude panel includes a new-session prompt and a preview/backup flow for hooks. Ollama has been retired: no auto-start, warm-up, or automatic fallback. Compatibility modules only report that the provider was removed. Voice transcription remains local; spoken text is answered through Claude. Screen analysis now sends a confirmed screenshot through Claude Code structured image input. Images are not stored in chat history; screen explanation cannot execute desktop tools. Wake-name screen questions ask for confirmation and capture a fresh frame. Explicit desktop commands such as “хром аш” use the existing command executor without waiting for an AI answer. Camera analysis remains disabled.

The previous UI update is described below.

# Glass and conversation update

Run `dist/companion-048/DoAI/DoAI.exe` with its complete folder. The native window now follows the animated island bounds so Windows acrylic does not blur the desktop outside the panel. Settings provides separate glass opacity (8–100%) and clear/soft/frosted material controls; the glass palette uses a subtle neutral tint. The character gallery adapts to narrow panels and has seven distinct emotion controls.

Local voice conversations use the selected speech language and concise spoken replies. Exact supported command sequences use the existing command executor without waiting for model inference. Speech recognition remains local; microphone quality and hardware still affect recognition and latency. The notes below describe older releases.

# Historical release: 0.38.0

See README.md for Home media controls, top Panel, six configurable agents and read-only Binance Spot balances. Run `dist/companion-038/DoAI/DoAI.exe`. Earlier notes follow.

# Current release: 0.37.0

Use `dist/companion-037/DoAI/DoAI.exe`. Music now defaults to local files. Character voices are configured in Settings → Voice. See README.md for current setup. The notes below are historical.

## Current release: 0.36.0

Run `dist/companion-036/DoAI/DoAI.exe`. See README.md for learning cards, folder search, routines, reply drafts and manual request recovery.

# Do AI Island 0.33.0

Run `dist/companion-033/DoAI/DoAI.exe`. Keep its complete folder. Current setup and behavior are documented at the top of [README.md](README.md), including 14 transparent chibi heads with continuous mouth, gaze, blink and petting animation, manual KK/RU/EN speech, independent chats, opt-in local screen context, and native trusted iPhone USB/Wi-Fi access. Native phone access covers explicit device/app metadata and selected media downloads, not screen mirroring or the complete iOS filesystem. The optional browser transfer remains separate.

For live commands, version 0.29 uses the selected-language Whisper path (the small GPU model when available). Vosk remains a lazy dictation fallback. Speech endpoint latency is roughly 400 ms at the current audio block size; decoding and speech synthesis add their own time. The older measurements and configuration below describe 0.24 and are retained for development history.

## Historical notes: 0.24

Run `dist/companion-024/DoAI/DoAI.exe` after fully quitting the old process. Keep models, voice-runtime and _internal beside the executable.

Companion mode adds per-frame vector gaze, expression reactions, and bounded voice follow-ups through the existing available-agent router. Spoken replies use opt-in Microsoft neural voices via edge-tts; audio RMS drives the mouth. Only fixed acknowledgement audio is cached, all general speech files are removed. Startup and message briefings use local connected chat names only and never add them to model history. Preferences allow disabling conversation follow-ups and startup briefings. Natural voice requires internet and may fall back to system speech; accent-free output is not guaranteed.

Recognition language is independent of UI language (Settings → Voice). Kazakh uses the bundled, unmodified Apache-2.0 Vosk small Kazakh 0.42 model. Kaito wake verification still uses Whisper-base; common Kazakh words are not added to wake aliases. A confirmed wake allows removing dictionary substitutions in the second pass. Model/decoder instances are warmed and reused; speech stays local. Silero VAD replaces the fixed RMS-only endpoint detector. Complete wake+command requests skip the acknowledgement delay; name-only requests acknowledge before capture. Capture stops after 600 ms of silence. Critical action confirmations and no-replay agent fallback remain intact.

Kazakh number words are understood only next to timer/volume units. ASR rejects an entire low-confidence utterance instead of deleting uncertain words (which could remove a negation). Native decoder access is serialized and cancellation checked between chunks. Models are prepared off the UI thread. Optional `--kazakh-smoke-test` runs only local file/silence input, never sensors.

The synthetic MMS comparison exposed substantial Whisper-base errors. Vosk correctly recognized the weather question and five-minute timer, and the trimmed wake+music sample dispatched correctly after consistent decoder padding. Other synthetic short words still failed; one “қайта қос” sample falsely woke Whisper, but did not execute a command. These are diagnostic samples, not a human-speaker accuracy benchmark or latency guarantee. Warm Kazakh decoder compute measured about 0.2–0.3 s on selected samples before padding; total wake latency includes recording, endpoint, Whisper and synthesis. Real microphone quality has not been measured.

Reproduce the pinned model download with `python tools/download_kazakh_model.py`. Official provenance, archive SHA-256, Apache license and model acknowledgements are in third_party/vosk-kazakh and the release licenses folder.

---

# Do AI Island 0.17.0

Run `dist/fast-voice-017/DoAI/DoAI.exe` after quitting older releases.

Wake capture now retains only 300 ms of pre-roll instead of sending up to 12 seconds of leading silence to Whisper. Name detection uses a 350 ms endpoint, deterministic single-beam decoding, a 40-token bound, and the Russian pronunciation path for Kaito/Кайто/Қайто. An early signal reveals the panel before full-command refinement. Exact recognized commands avoid a second language decode. Short commands skip the second VAD pass; low input levels are normalized with bounded gain. Lower microphone thresholds admit quieter speech. Low-confidence and highly repetitive transcripts are refused. Other names retain their configured language.

The brief wake acknowledgement uses Windows speech to avoid cold voice-clone generation latency. Full answers retain the selected system or cloned voice. Microphone capture still pauses during acknowledgement/playback. Turning voice on remains explicit; tests do not activate hardware.

Automatic handoff now covers authentication, connection, missing application/model and quota failures. It tries configured local Ollama first, then configured cloud/CLI adapters; remote compatible APIs without a stored key are skipped. Local image turns never cross to cloud fallback. The tool dispatcher and fresh critical-action approvals stay active after handoff. Once any tool is dispatched, no alternate agent replays the turn. Missing agents produce an explicit failure rather than a success claim.

Validation: 77 targeted cases pass, including silence trimming, quiet input, one-pass mixed-language commands, agent handoff, and no replay after tool dispatch. The final fast path recognized the Russian and Kazakh synthetic Kaito samples (2.48 seconds cold, 0.84 seconds warm); the English synthetic sample missed the name. This excludes recording and endpoint time and is not a microphone latency guarantee. The Kazakh synthetic full-command sample remains unreliable. The experimental Sherpa detector failed these samples and is not shipped. The Whisper-small download stalled and is not shipped; this release uses existing verified Whisper-base weights. No new cloud ASR service is used.

The packaged 0.17 executable passes GUI startup, camera-page startup with sensors off, offline recognition, muted music and command-pipeline checks. Packaged code, UI/logo files and base-model size were verified; the experimental detector is absent. The two quota-regression failures were repaired and their targeted retry passed.

---

# Do AI Island 0.16.0

Run `dist/voice-grok-016/DoAI/DoAI.exe` after fully quitting older releases. Keep the full folder together.

Enable name listening with the chat header microphone. Once the chosen name is recognized, the voice panel appears immediately, the selected voice acknowledges, and recording starts after the acknowledgement to avoid self-triggering. A name plus command in one utterance is also supported. After roughly 0.8 seconds of silence, the recorded request is sent automatically and the reply is spoken. Escape cancels. Wake monitoring resumes on the next idle tick instead of waiting for a three-second scheduling boundary. Recognition and speech generation still depend on local hardware; this is not an instant hardware wake-word detector. Existing per-action desktop approvals remain required.

Home shortcuts use monochrome vector brand logos from Lobe Icons 1.95.1 (MIT; see `licenses/lobe-icons`). Individual character skins remain separate from brand identity. Grok on Home opens https://grok.com/ in the browser. Agents → Grok API prepares the official https://api.x.ai/v1 endpoint and grok-4.7 model; entering your own key is required. API access is paid and is separate from free web access. Keys use Windows Credential Manager. This adapter supports text chat; explicit local commands still use Do AI's command router. No paid account, API key or billing was created or used for validation.

Source validation: 56 voice/command tests pass, including voice-panel opening before acknowledgement and automatic turn sequencing. QML page checks run without camera or microphone capture. Actual recognition quality remains subject to the limitations described in 0.15.

---

# Do AI Island 0.15.0

Run `dist/commands-015/DoAI/DoAI.exe` with its complete folder. Fully quit the old release first; the single-instance guard otherwise reveals that release instead of updating it.

The panel retracts 0.8 seconds after pointer leave on every page, including focused forms and active conversations. The obsolete Always Show preference no longer prevents hiding. Pin, onboarding, a pending approval and an open native file chooser keep it visible. Returning to the top-center activation area reveals it without waiting for the animated input mask to expand. Sensor indicators remain visible on the small hidden character.

Set the assistant name in Settings → Voice. The microphone button in the chat header arms/disarms name listening; the composer microphone still starts manual dictation. Arming wake mode also enables voice and spoken answers, and switches the demonstration provider to local Ollama if needed. Say the chosen name alone to hear the listening acknowledgement and then give a command, or say the name and command together. Kaito accepts the spelling variants Кайто and Қайто; it does not accept the common word «қайта». Escape pauses wake listening until explicitly resumed. The microphone pauses during speech playback. Spoken questions receive spoken answers even if the separate read-all-answers checkbox was off.

Exact low-impact commands use a local deterministic route before the AI: open known sites or an explicit HTTP(S) address, open an allowlisted installed application, play/pause/stop/skip music, set volume, mute and start/stop a countdown. Kazakh, Russian and English text forms are supported. Negation, questions, unknown targets and compound instructions go through the normal agent instead of being partially executed. Direct commands are cancellable, audited, and recorded in chat history. Replies report failures rather than pretending an operation succeeded.

«Музыка қой» / «play music» resumes the native player, selects a favorite/local track or starts the default radio. A named track is matched against the local library; otherwise YouTube Music search opens and the user chooses a result. The app only announces native playback after the player reports that it is playing. It does not claim automatic playback of arbitrary online songs, a Spotify account connection, or Premium-only playback on a Free account.

Main chat and camera-off local voice conversation expose the existing computer tools. File mutations, window enumeration/control, typing, shortcuts and mouse operations retain fresh per-action confirmation, even when a stale remembered allowance exists. The camera page continues to use local Ollama only; turns containing a camera image have no computer-action tools. A recognized direct voice command does not sample the camera. No microphone or webcam is activated by the automated tests.

Offline recognition uses proper-name vocabulary hints and ends a phrase after 0.8 seconds of silence. Saved-audio decoding now uses the installed PyAV API directly before passing float32 mono samples to Whisper. Actual synthetic Russian speech was recognized as «Кайто, открой Ютуб» and routed correctly. The synthetic English sample recognized the name but mistranscribed YouTube; the Kazakh sample did not reliably recognize the wake phrase. These tests do not establish accuracy for a real speaker. Whisper-base quality, especially Kazakh, remains a practical limitation; the text-command route is independent of speech accuracy.

Validation: all 190 collected automated cases pass across isolated groups, including command parsing, wake acknowledgement ordering, forced spoken responses, cancellation, fresh desktop approvals, music readiness, hidden microphone indicators and saved-WAV decoding. Native QML checks cover every page; a separate real-window check verifies pointer-leave hiding, reopening from outside the small animated mask, and pin behavior with zero QML warnings. Tests use synthetic input and mocked website/TTS endpoints; they do not activate the user's microphone or webcam. Legacy widget tests still emit Qt deprecation warnings.

The packaged 0.15 executable passes GUI startup, camera-page startup with capture off, offline recognition, muted native music and command-pipeline checks. The last check verifies acknowledgement → one mocked website launch → spoken-reply routing, plus real muted playback/stop of generated audio. All 39 packaged QML/language files match source; the speech runtime, Whisper weights and pinned model/vendor hashes are verified. The embedded executable archive is checked for the final auto-hide correction. The release was rebuilt in a fresh build directory after a stale PyInstaller cache was detected.

---

# Do AI Island 0.14.0

Run `dist/clear-014/DoAI/DoAI.exe` with its complete folder. Quit the older version first; the existing single-instance guard otherwise opens that instance.

Text uses Qt CurveTextRendering, icons use analytic curve rendering with thicker strokes at 18 logical pixels, and nested offscreen texture layers are removed. Small labels have a 12-pixel minimum. The top dock remains compact with two rounded bottom corners. Pointer leave retracts all pages after 1.2 seconds, including focused forms and busy conversations. Pin, Always Show, onboarding, approvals and open native file dialogs keep the panel visible.

Chat → Camera opens a local-only camera and voice page. Camera activation is explicit and session-only. A persistent backend sink owns the latest frame independently of page loading, so hiding the panel does not restart the webcam. Preview forwarding is capped at 15 fps; only a requested frame is converted to JPEG (maximum 960 × 720). Frames older than two seconds are refused. Device disconnection clears the frame and never opens another camera automatically. No camera images are saved, sent to cloud agents, or retained in conversation history. The small dock retains an activity indicator while sensors are active.

The phone button starts a local half-duplex conversation with or without the camera. Each utterance is transcribed using offline Whisper, sent to local Ollama, then read by the selected Windows or cloned voice. The microphone starts again only after playback completes, so it does not transcribe its own answer. Three silent listening windows stop the session. Stop and Escape cancel recording/inference/playback and turn the camera off; generation tokens prevent late callbacks from restarting capture. Voice chat has no computer-action tools or cloud fallback. Main chat keeps its existing agent selection. A webcam frame is sampled at the end of a spoken question, rather than continuously analyzed. Spoken turn latency depends on local hardware and model loading; this is not simultaneous real-time video understanding.

Camera and microphone hardware are never activated by startup or automated checks. Camera tests use synthetic frames. The new `--camera-smoke-test` entry point loads the packaged camera page with capture off. The three interface languages remain Kazakh, English and Russian. Prior offline speech quality and model licensing limitations below still apply.

Validation: 142 automated cases pass across isolated groups, including frame freshness, local-only routing, release of image data, microphone/speech sequencing, late callback cancellation and pointer-leave behavior. Native QML checks pass at 100%, 125%, 150% and 200% display scaling. A generated white frame reached VideoOutput, survived page recreation, and cleared on Stop; no hardware camera was used. Real local vision correctly described a generated circle above a rectangle, taking 55.03 seconds including cold model loading while the release was building. This is a functional test, not a claim of real-time response. Actual webcam/microphone permissions and the user's room acoustics still need first-use checking in the app.

The idle sample used 0.20% of one CPU core hidden and 1.76% compact. Eight opening/closing transitions yielded 143 frame intervals: median 15.84 ms, 95th percentile 18.26 ms, maximum 25.68 ms, none over 33 ms. These are measurements on this machine, with no camera capture or model inference running during the motion test.

The 0.14 executable passes GUI startup, camera-page startup with capture off, offline recognition, native music, and muted cloned-speech playback/cancellation checks. The first cold packaged clone check timed out; a standalone synthetic generation then completed in 14.75 seconds and the packaged retry passed. All 39 packaged QML/language files match source, and pinned voice-model/vendor hashes are verified. Hardware webcam and microphone capture are left for the user's explicit first activation.

---

# Do AI Island 0.13.0

Run `dist/voice-013/DoAI/DoAI.exe` with its entire folder, including `voice-runtime`. Quit older releases first. This version includes the top dock, native music and vector skins described below.

## Local voice cloning

Settings → Voice → folder selects a local WAV, MP3, FLAC, Ogg, M4A or AAC recording. Use clear speech from one person without music, ideally 5–30 seconds. Import retains up to 30 seconds as a mono WAV in the local Do AI data folder; the original file is unchanged. Clips shorter than 3 seconds, silence, network URLs and files over 64 MB are rejected. Selecting a sample enables **My voice** and reading answers aloud. Play previews it; Stop or Escape cancels inference and playback; the × button restores Windows speech. Wake acknowledgements use the selected voice too. This is generated speech with a similar vocal tone, not a guarantee of an exact reproduction.

The offline pipeline uses Meta MMS-TTS models for Kazakh, Russian and English, then OpenVoice V2 to convert the synthesized tone using the chosen sample. It requires no API key and sends neither text nor reference recordings to a service. A separate portable Python process uses two CPU threads; model imports and inference never execute in the UI process. Audio is delivered in bounded chunks. The helper keeps models warm between nearby requests and releases them after two idle minutes. Cancellation terminates only that helper. A cold start takes longer than later utterances. The mouth animation follows actual audio playback rather than model loading.

Source models are pinned in `voice_engine/sources.json`. `python tools/build_voice_runtime.py` builds the optional runtime using public downloads; `build/island.ps1` copies an existing runtime into the distribution. Runtime inference is forced offline and uses local model paths. OpenVoice is MIT licensed. Meta MMS weights are **CC-BY-NC 4.0**, so this bundled speech model combination is for noncommercial use; retain their model cards and licenses when sharing the build. Python and dependency notices remain in the runtime and its package metadata. Windows speech remains available without the extra model runtime.

Validation: 134 automated test cases pass across isolated groups; the legacy widget startup check needs its isolated retry as noted below. Normal and 2× QML checks pass. Real offline synthesis and tone conversion generated WAV files in all three languages using a synthetic test reference. Short warm-process samples took 5.64 seconds for Kazakh, 3.72 for Russian and 3.84 for English on this machine. A muted playback test exercises loading/speaking/idle transitions and immediate cancellation while the UI event loop continues. Local Whisper-base transcription recovered the English and Russian test sentences; its Kazakh transcript was unreliable, so Kazakh pronunciation quality still needs listening evaluation with the chosen reference. No real person's recording was used in these tests.

The packaged 0.13.0 executable passes native GUI startup, offline speech recognition, music playback, and real offline cloned speech playback/cancellation checks. The voice helper clears the DLL search directory inherited from the frozen parent so its scientific libraries load from its own runtime. File choosers hold the panel open until selection or cancellation. All packaged UI files and pinned voice-model/vendor hashes are checked against the verified source.

---

# Do AI Island 0.12.0

Run `dist/docked-012/DoAI/DoAI.exe` with its entire folder. Quit older Do AI versions first. Two older releases were observed running together during development. New 0.12 launches share one instance per user data directory and reveal the existing window on repeat launch.

## Top dock, motion and music

The island is flush with the monitor's top center under the camera. Its upper corners are square and only its lower corners are rounded. The native mouse region follows that shape; redundant updates are cached and coalesced to one per frame. The menu and dock are icons with hover labels. The chat, quota details and essential forms retain readable text.

Streaming text notifications are batched every 50 ms. The full conversation is no longer copied through the global QML state; the existing incremental list model carries messages. Hidden idle ticks do not rebuild the UI, animation preferences are cached, and hidden skin previews stop animating. Cat, Ghost, Moth and Nova join Orbit, Seed and Ribbon as original vector skins.

The music page plays user-selected MP3, FLAC, WAV, Ogg, Opus, M4A, AAC and WMA files through Qt Multimedia (codec availability varies). It has a local persistent library, favorites, search, queue, shuffle, repeat, seeking and volume. Removing a library item never deletes the file. SomaFM's Groove Salad, Drone Zone and Indie Pop Rocks use the broadcaster's [public external-player playlists](https://somafm.com/listen/), fetched only when Play is pressed. No radio music is bundled or downloaded to the library. The audio engine loads on first playback; its progress updates are separate from the main interface.

Spotify Free remains available through the official web player. Spotify's [Web Playback SDK](https://developer.spotify.com/documentation/web-playback-sdk/reference) requires Premium for full in-app playback. This release does not claim a QR account connection or synchronize Spotify liked tracks. Its Favorites list belongs to Do AI. No Spotify credentials or browser sessions are read.

Validation: all 127 automated test cases passed across isolated groups. The legacy widget startup check exceeded its 20-second subprocess deadline in a grouped run; its isolated retry passed in 6.2 seconds. Audio-backend tests run in their own subprocess so Qt widget and multimedia lifecycles remain separate. Normal and 2× QML checks cover all pages, three languages, seven skins, music sections, chat drafts, Enter-to-send, approval states and the two-corner input mask. Muted local audio passed play/pause/resume/seek checks; a live SomaFM stream played and advanced without errors.

On this machine, the compact idle sample fell from 2.73% to 1.56% of one CPU core; the hidden sample fell from 0.58% to 0.39%. An eight-transition run recorded a 7.04 ms median frame interval, 16.69 ms at the 95th percentile and a 37.51 ms maximum (271 intervals, one over 33 ms). These are local measurements, not a guarantee of identical performance on other hardware. Screenshots use synthetic quota values for layout checks.

The packaged 0.12.0 executable passes GUI startup, offline speech recognition and muted music playback checks. QML loads with zero warnings; all 38 packaged UI/language files match source. The offline voice model, native audio backend, relay, quota adapters and supplied licenses are included.

---

# Do AI Island 0.11.0

Run `dist/island-011/DoAI/DoAI.exe` and keep the entire folder together, including `_internal/`, `models/`, `relay/` and `licenses/`. Existing settings, notes and local AI models are retained.

## Interface and agent plans

The user-supplied Coucou Windows archive informs the new header, side-by-side overview cards, agent catalog, usage views and bottom chat composer. Do AI retains its own vector character and icons, black/white themes and Kazakh/English/Russian interface. The expanded overview is 520 × 190 logical pixels; chat grows from 270 to 330 high. The compact pill is 244 × 44 and the hidden character is 46 × 30. Pin keeps the panel open; Settings → General offers expand on hover. Ctrl+Left/Right switches dock tabs, Ctrl+1…8 selects them, Ctrl+P pins, Ctrl+, opens settings and Escape collapses.

The catalog detects supported local installations (Codex, Gemini CLI, Copilot CLI, OpenCode, Cursor, Hermes, Amp, LM Studio), opens them and lets you add/remove shortcuts. It does not install those programs. Main chat supports Claude Code, Ollama, Claude API and configured compatible API profiles; catalog launchers open their own applications. Quota fallback remains limited to configured chat providers, without replaying completed tools.

Click the Codex badge and enable **Show Codex limits** to use your signed-in Codex CLI. A background worker reads `account/rateLimits/read` through the official [Codex app-server protocol](https://learn.chatgpt.com/docs/app-server), at most once per minute while the overview/usage view is open. It initializes a short-lived process, reads the limits, and closes it; it creates no chat and performs no inference. Multi-bucket accounts retain separate limits and each window's reported duration. Claude limits and reset dates come from the existing Claude Code StatusLine hooks; install them through the visible, confirmed hook action. Unknown values remain dashes. Expired reset timestamps show Refresh needed until new data arrives. The header shows the lowest remaining allowance among reported windows, and the detail view shows each window. API and other CLI providers expose no fabricated subscription percentages.

Validation: 119 automated tests passed across the regression and final quota checks. Normal and 2× QML rendering passed, including all three languages, navigation, saved chat drafts, Enter-to-send, input-mask corners, catalog validation, and read-only protocol/timeout tests. Real installed Codex usage was read successfully. Layout screenshots use synthetic plan data. The eight-transition animation check measured 8.1 ms median, 14.4 ms at the 95th percentile and 32.9 ms maximum on this machine (238 intervals, none over 33 ms). The packaged 0.11.0 EXE starts with zero QML warnings and passes offline speech inference on synthetic silence. All 37 packaged QML/language files match verified source; both quota adapters, the voice model, relay and MIT notice are present.

Coucou's MIT source attribution is supplied in THIRD_PARTY_NOTICES.md and licenses/coucou/LICENSE. Its proprietary mascot and artwork are not redistributed.

## Earlier versions

## Refined 0.10.1

The overview follows the supplied compact dashboard reference: a quota card beside named agent buttons, a small usage badge, soft neutral cards, and a rounded dock. It opens as the default tab. Important action labels are visible again, including Save, Add, Start, Attach and Use in chat. The selected dock tab shows its name; secondary navigation retains hover labels. The panel is 460 × 255 so the two cards and useful text remain legible; the hidden character remains 46 × 30. All three languages and name-triggered voice are retained.

Quota numbers come only from reported agent data. Unknown values remain dashes with a visible no-data label. The dashboard does not invent Codex, GitHub, Gemini accounts, plan tiers or reset times; it offers installed/configured agent profiles.

Validation: 105 automated tests passed. The packaged EXE starts without QML warnings and passes offline speech inference on synthetic silence. Packaged UI and language files match verified source. Page rendering passed at normal and 2× scaling, checking the shell, mascot and header controls through navigation, including all three languages. The production shell retains the antialiased vector renderer; independent layers isolate scrollable content from navigation. A short animation run during packaging measured a median 8.77 ms interval, 95th percentile 15.84 ms and maximum 38 ms (2 of 261 intervals over 33 ms); this is machine-specific. Screenshots in `artifacts/refined-0101/` and `artifacts/refined-0101-2x/` use synthetic quota data for layout checks.

## Compact 0.10

- Expanded panels are 330 × 255 logical pixels, one quarter of the previous 660 × 510 area. The hidden character stays 46 × 30. The rounded outline is inset from the native input mask so Windows does not clip its anti-aliased edge. The shell is composed in one Qt layer to prevent clipped pages from intermittently erasing its frame and mascot.
- Main navigation and action buttons use vector icons with hover labels and accessible names. Settings use four categories; forms and lists scroll within the small panel. Essential message content and permission decisions retain text.
- The globe button switches immediately between Қазақша, English and Русский. The selected language is saved and also controls the wake acknowledgement.
- In Settings → microphone, enable the microphone and name wake option, then press the check icon to save. Say the configured name alone, or add a command after it. The assistant says “Тыңдап тұрмын.”, “I’m listening.” or “Слушаю вас.” before processing the command or starting the next microphone capture. Follow-up recording ends after about 1.1 seconds of silence, 8 seconds without speech, or 30 seconds maximum. Escape cancels the interaction and pauses wake listening.

## Run from source

Windows 10/11 x64, Python 3.11 or newer:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install --only-binary=:all: -r requirements.txt
.venv\Scripts\python main.py
```

Only prebuilt wheels are required; Visual Studio is not needed. Run the tests with `python -m pytest -q`. For a startup check without OS integrations use `python main.py --smoke-test`. On this workspace the preinstalled dependencies are in `.deps` and the build dependencies in `.builddeps`.

## Use

- First launch asks for an assistant name and language. Settings exposes pure black, pure white and system themes, screen, hotkey, auto-hide and reduced motion. The + dock button chooses modules and the original Orbit, Seed or Ribbon character.
- Hover at the top center to reveal the pill; click its character to expand. Drag the character upward to dock. `Ctrl+Alt+Space` reveals and focuses the input. Escape cancels the current interaction, pauses wake listening and collapses the island.
- The right slot shows exactly one icon: pen when idle, microphone in empty focused input, paperclip when typing. Enter sends; Shift+Enter inserts up to three lines. Files can also be dropped on the island.
- Home, Claude, Music, Chat, Timer, Inbox, Clipboard and Notes share the panel. The speaker button opens master volume. `timer 25 min` starts a timer locally.
- Music, clipboard history and voice are opt-in. Clipboard stays local until an explicit AI action and Send. Clear removes cached clipboard images too. Protected clipboard formats are ignored.
- The menu includes screen analysis: confirm capture, then review the question and press Enter to send. Captures remain in memory. Local mode uses the installed Ollama vision model. Cloud mode uses the explicitly configured endpoint.

## AI and privacy

Fresh installations use Demo without a key. Existing Ollama preferences remain active. Select `ollama` for the user's existing free local models (`qwen3:4b-local` and `qwen3.5:2b`, editable); local mode never automatically switches to a paid API. Quota handoff only runs after a cloud adapter reports an exhausted quota. Ollama must be installed separately. PDF attachments use Anthropic's document input; local models show an unsupported-document message.

Select `anthropic` and enter a key for cloud streaming. Keys entered in this interface are stored in Windows Credential Manager through keyring. The endpoint is explicit; `ANTHROPIC_BASE_URL` is ignored. The requested model default is `claude-sonnet-5-5`, editable because availability depends on the account. No API calls were made during automated tests.

Tools pass through `PermissionManager`. File/system mutations remain disabled in the island. Clipboard reads always require a new approval. Always requires a second confirmation; permissions can be revoked. `web_search` opens a browser search after approval and does not claim to read search results. Demo recognizes `open notepad` for testing Allow/Deny without an API key; other Demo replies explain configuration.

No telemetry or account is added. Data is stored in `%APPDATA%\DoAI` (or `DOAI_DATA_DIR` for isolated tests). Audit records redact key-like values and omit clipboard/file-read results. Notes and local history are unencrypted local data. Old legacy DPAPI key files remain readable for migration; the new interface never creates them.

## Claude Code hooks

Settings → Install hooks shows an exact diff before writing `~/.claude/settings.json`. Apply creates a timestamped backup and checks that the original file has not changed. Uninstall removes only this installation's exact marked entries. Existing user hooks and an existing status line are preserved. Start a new Claude session after applying.

The preferred helper is `relay/DoAIRelay.exe`, a small standalone .NET Framework executable compiled with the compiler already included in Windows, without Visual Studio. The Python/onedir implementation remains a fallback and source-development entry point. It sends bounded JSON over authenticated HTTP to a random port on **127.0.0.1**, using a per-install Credential Manager token. `relay.json` contains the port only. A fresh UI heartbeat is required. Missing/stale UI, connection failure, malformed input or unanswered requests produce no decision so the CLI continues its normal flow. Interactive decisions may wait up to 60 seconds; noninteractive events return immediately.

PermissionRequest outputs use `hookSpecificOutput.decision`. AskUserQuestion uses PreToolUse `updatedInput` and retains the full original input. Always only applies a suggested addRules/allow rule after the second confirmation. Generic adapters cannot return permission decisions. Disable auto-peek to keep requests in Inbox. Status-line usage shows a dash when rate-limit information is absent.

Official protocol references: [hooks](https://code.claude.com/docs/en/hooks), [status line](https://code.claude.com/docs/en/statusline), [Messages streaming](https://platform.claude.com/docs/en/build-with-claude/streaming). The exec-form hook requires a Claude Code version supporting `command` plus `args`.

## Voice

Enable voice explicitly. The offline model is read from `models/whisper-base` beside the executable or downloaded, on request, into the data folder. Microphone status remains visible. Hold the configured dictation key, speak, release, review the recognized text and target window, then confirm insertion. No Enter key is sent. This extra review preserves the user's earlier requirement to confirm each computer action.

Wake listening recognizes the chosen name, optionally prefixed with `OK` or `Hey`, using offline Whisper phrase detection. It supports arbitrary assistant names without a pre-trained name-specific wake model, but consumes more resources than a dedicated wake-word detector. Escape pauses it until an explicit wake or settings save. The microphone is paused during the spoken acknowledgement to avoid hearing its own reply. TTS uses installed Windows voices; when Kazakh is unavailable it prefers a Russian voice, then another installed voice. On this laptop the acknowledgement was tested with `ru_RU`; Kazakh pronunciation depends on the installed voice. Mouth movement is rhythmic, not phoneme-accurate.

Notetaker records microphone and optional WASAPI loopback, then transcribes locally. A one-time reminder asks you to notify participants. Temporary meeting WAVs are removed after transcription/cancellation/error; dictation stays in RAM. A process crash may leave a temporary meeting file in `recording-temp`, which can be deleted from the data folder. Summary + action items are sent only by pressing the summary button and are saved with the transcript in Notes. Meetings are limited to 30 minutes; dictation to two minutes.

## Build

```powershell
.\build\island.ps1 -Python .venv\Scripts\python.exe
python tools/collect_licenses.py
```

Output: `dist/island-011/DoAI/`. PyInstaller uses `build/island.spec`; `build/relay.ps1` builds the preferred relay independently. `build/DoAI.iss` creates a per-user Inno Setup installer if ISCC is installed. There is no system-wide startup entry; startup is opt-in under the current user's registry. Uninstall retains personal data and does not silently rewrite Claude settings; uninstall hooks in Settings first.

Updates are manual. Set `release_manifest_url` (HTTPS) and `release_public_key` (pinned 2048–4096-bit RSA modulus in hex) in config for a real publisher. The envelope is `{payload:{version,url,sha256},signature}`. Sign UTF-8 canonical JSON (`sort_keys=True`, compact separators, `ensure_ascii=False`) using RSA PKCS#1 v1.5 / SHA-256. Verification rejects unsigned/tampered manifests, insecure URLs and invalid digests. No publisher key or update server was invented; the default shows that updates are unconfigured. No executable is downloaded or run automatically.

## Extend

Add a tool in `doai/services/toolset.py` using the existing `Tool` schema and a permission tier, implement OS work in `platform_win.py`, add all three `action_<name>` translations, and test the executor with mocks. Do not expose CRITICAL tools in the island. Arguments are validated before execution.

Implement `AgentAdapter.normalize()` in `doai/services/adapters.py` to map read-only agent events to the session reducer. The existing generic adapter accepts `adapter_event:true`, `session_id`, `agent`, `project`, `event` (`start`, `action`, `message`, `done`, `error`), `step` (`read`, `edit`, `test`), `action` and `message`. Send to the same authenticated `/event` endpoint using the local relay. Permission payloads and editable file paths are discarded. No phone companion is implemented. Email is an optional local IMAP reader described below.

## Monochrome 0.9

- The island uses pure black and white, round vector controls, vector icons, a 46 × 30 hidden character and a configurable dock of up to eight modules. The three original character skins blink, follow the pointer and react to speaking. Reduced motion remains available.
- Choose Agents for Claude Code, Ollama, Claude API, a custom compatible chat endpoint or an installed native agent executable. Claude Code uses the installed CLI and its own login; choose Open CLI to sign in there. It runs text-only chat with tools and customization discovery disabled. Native executable launchers open independent interactive agent windows; arbitrary external agents are not silently connected to the chat.
- Custom API profiles require an HTTPS endpoint (HTTP is allowed only on loopback), model and optionally an API key. Keys are stored in Windows Credential Manager. This adapter supports text chat through /chat/completions; it does not execute remote tools or accept image attachments. Local vision and Claude API retain their existing image support.
- Remaining five-hour and weekly quotas are shown only when a Claude status-line event actually supplies them. Other agents show unknown; no subscription or quota values are guessed. A quota error can hand the chat to Ollama first, then configured compatible endpoints. The switch and conversation are retained. Once a tool has been requested, automatic replay is disabled. This does not transfer or resume work in an external CLI session.
- Music selects Spotify’s Windows media session. Open Spotify from the Music tab, sign in in Spotify and start playback. Metadata and play/pause/previous/next use the local Windows media controls; no Spotify API key or account password is collected by Do AI.
- Mail connects to an explicitly entered TLS IMAP server with an app password. It refreshes every minute, reads the most recent 30 message headers without marking messages read, and shows unread count, sender, subject and date. Message bodies and remote images are not loaded or sent to AI. Credentials use Windows Credential Manager; Disconnect removes the saved password. OAuth-only accounts are not supported by this initial adapter.
- Timer is countdown-only with 5/15/25/45-minute presets and a custom duration. Chat and mail use persistent Qt list models; regular state refreshes no longer recreate their rows. Panel loading is asynchronous to avoid first-open stalls. API calls, mailbox polling and local media requests stay off the UI thread.

CLI integration references: [official flags and authentication commands](https://code.claude.com/docs/en/cli-reference). Real account login, quota exhaustion, Spotify playback and IMAP access require the user’s installed apps/accounts; automated checks use synthetic data and mocked network responses.

## Decisions and validation limits

- Version 0.10 validation: 105 automated tests passed. The QML harness passed without warnings at normal and 2× scaling, with all three languages, compact settings, agent setup, synthetic mail and approvals. The rounded corner has an automated continuity check; the shell is also checked after every page and language transition. The packaged EXE loaded without QML warnings and completed offline speech inference on synthetic silence. Packaged QML and language files match the verified source. Native Windows TTS completed the acknowledgement; full microphone name detection remains a hardware acceptance check. Direct desktop inspection could not complete because the computer-use approval timed out.
- Compact animation measurement after the compositor fix: 284 frame intervals, median 8.30 ms, 95th percentile 14.53 ms, maximum 30.99 ms, none over 33 ms. This short synthetic run does not guarantee performance under all workloads. Artifacts are in `artifacts/compact-010/` and `artifacts/compact-010-2x/`.
- Version 0.9 validation: 100 automated tests passed, including stable list updates, read-only email, agent command isolation, latest-session quota display and quota handoff without replaying tools. All QML pages, agent setup and synthetic mail views passed with no warnings; the interface was also checked at 2× scaling in Kazakh. Windows uses OpenGL with the basic Qt render loop to avoid missing borders and vector fragments on this machine; explicit QSG environment overrides remain respected.
- Eight open/close transitions on this laptop produced 160 measured frame intervals: median 15.56 ms, 95th percentile 19.82 ms, maximum 27.36 ms, with none over 33 ms. This short synthetic run is not a guarantee under all workloads. The packaged GUI startup and offline speech inference on synthetic silence both exited successfully.
- Previous version 0.8 validation: 93 automated tests passed. The packaged EXE loaded QML without warnings and passed offline speech inference on synthetic silence. The packaged helper completed both permission-denial and question-answer round trips through the actual Qt controller. Initial masking and all panel/card layouts passed the QML harness.
- This is a new Qt Quick shell around the existing Python services. Legacy files remain for compatibility. All visible new surfaces use one window and a rounded input mask; outside the island does not receive input.
- The initial Python relay missed the latency target (median ~308 ms running, ~486 ms closed). The small .NET replacement measured 157 ms median / 281 ms maximum running and 172 ms median / 188 ms maximum closed in 12 launches each; the synthetic permission round trip was 244 ms. Measurements are machine-specific, not a guarantee on every PC.
- With voice and integrations off, the Windows QML process measured 122 MB working set / 0.98% of one CPU core at L0 and 123 MB / 1.56% at L1 over eight-second samples. Optional voice/AI models use additional memory and CPU. Deferring the unused Anthropic SDK import removed about 45 MB from initial idle memory.
- Full file diffs are bounded to 1 MB, only within the reported project, with sensitive paths excluded. When a full snapshot is unavailable, the diff covers the provided tool change only. Weekly metrics now use timestamps; old sessions without dated metrics contribute duration but no guessed action counts.
- UI screenshots and synthetic Claude sessions are reproducible with `tools/check_island_qml.py`. `tools/benchmark_island.py` measures actual Windows Qt CPU and working set. Results and packaged smoke checks are recorded in `artifacts/island/`.
- Claude Code CLI and Inno Setup were not installed on the development machine. Hook JSON/relay decisions were tested locally through the actual Qt cards and packaged helper; a real logged-in Claude permission round trip and an Inno installer run still require those programs. All QML pages were rendered at normal scaling and with a 2× scale override; physical multiple-monitor behavior, microphone/WASAPI meeting capture and sustained 60 fps still need hardware acceptance testing. No personal screen or meeting audio was captured for automated QA.

Validation for 0.18: 205 regression tests passed (legacy startup/dock suites excluded), all QML pages and approval states loaded cleanly, and the final targeted voice/clone/command checks passed. A separate 35.87-second public publisher sample from https://huggingface.co/datasets/Speech-data/Kazakh-Speech-Dataset produced 20 word errors against 59 reference words (33.9% WER); this single sample is not a population benchmark. Synthetic timing/command checks and this sample remain diagnostic artifacts only, not bundled audio. The user's microphone has not been activated for testing.

The completed 0.18 portable bundle passes native GUI, camera-page (sensors off), Whisper silence, muted music, command-routing and Kazakh ASR smoke checks. The packaged weather sample returned the expected Kazakh transcript in 0.469 seconds of warm decode, excluding listening/wake/TTS. Packaged model hashes, Vosk DLLs, UI files and notices match source; the copied clone runtime matches the prior verified release. No microphone or webcam was activated.


## 0.19 automatic voice turns

Wake acknowledgement starts once the name is recognized, while command refinement can continue on the existing captured audio. Only the active agent skin is shown for listening, thinking and speech; critical tool approvals temporarily replace it. Manual microphone and name follow-up both auto-stop and auto-send without a transcript editor. Typed chat and explicit dictation retain their editors.

Auto speech language uses multilingual Whisper and a Kazakh Vosk pass; exact brand commands are retained instead of overwritten by dictionary substitutions. Alternate English/Russian decoding accepts only exact supported commands. No fuzzy ordinary-word-to-YouTube rewrite is used. Reply language is separate from interface locale. Recognition remains fallible, especially short mixed-language phrases and numbers; synthetic diagnostics are not an accuracy guarantee.

Read-only readiness selection skips known exhausted limits and missing local models. Remote keys only indicate configuration, not a verified balance. The actual request checks availability and voice retries configured alternatives even when the typed-chat fallback switch is off. No retry occurs after tool dispatch. No API limit is bypassed, and existing action confirmations remain required.

Validation: 218 regression checks passed, followed by the final targeted voice/language checks. Native QML pages, skin-only mode and critical approvals render without warnings. The 0.19 executable passed GUI, camera-page, voice, muted music and command-routing smoke checks. Packaged compiled modules match the final source; model hashes, relay, native DLLs and clone runtime were verified. A local Kazakh weather WAV decoded correctly in 0.422 seconds warm (excluding listening and wake detection). Short mixed-language ASR is still imperfect; the synthetic YouTube sample was not recognized reliably.


## 0.20 Kazakh commands and GPU speech

The wake decoder is independently testable with saved WAVs. Short mixed-language brand commands receive one unprompted Kazakh audio decode after independent name verification. This preserves the verb instead of replacing a Russian word with a guessed action, and removes the former chain of repeated auto/English/Russian passes. Negations, including fused and Latin `ashpa`, stop refinement. Questions about YouTube remain questions. Failed brand refinement starts fresh listening rather than submitting a corrupted imperative to an agent.

Whisper-small uses NVIDIA INT8/FP16 when existing local CUDA 12 libraries can be loaded. The libraries are loaded only in the process; drivers and system PATH are unchanged. Models warm on the voice worker. GPU creation or inference failure switches to CPU; fast CPU capture uses Whisper-base. Keep both models. Known local CUDA locations include the application's optional gpu folder, the existing Ollama cuda_v12 directory and CUDA_PATH/bin. CUDA DLLs are not redistributed by this release.

Pinned model: https://huggingface.co/Systran/faster-whisper-small/tree/536b0662742c02347bc0e980a01041f333bce120 . Model hashes and upstream MIT notices are in third_party/whisper-small. GPU support follows https://github.com/SYSTRAN/faster-whisper . Experimental Kazakh-tuned models were evaluated but are not included in this release because they did not improve the target command samples.

Local synthetic Windows-voice diagnostic: the exact Kazakh YouTube command was decoded and routed correctly in 0.641 seconds after warm-up; name detection was 0.346 seconds. This excludes utterance recording, the 0.35-second speech endpoint, TTS and browser startup, and is not a guarantee for the user's microphone. The negative command did not open a site. Tests never launch a real website from test audio.

Final 0.20 validation: 235 regression tests passed. The packaged executable passed all five native UI/voice/music/command checks without QML warnings. Saved-WAV wake checks passed on the real NVIDIA backend (YouTube command 0.545 s, negative command 0.313 s) and forced CPU fallback (YouTube command 1.675 s). These are warm decode timings, not microphone-to-browser latency. Final compiled modules match source; all three speech-model hashes and the copied voice runtime match. No actual website was launched by test audio.


## 0.21 in-island web messaging
See MESSENGERS.md for session lifetime, direct replies, notification limits and account validation. Qt WebEngineQuick is bundled with the main EXE. No private messaging API or DOM-based automatic sending is used.

### Memory usage

The fast local speech model stays warm for the wake name. Additional verification/dictation Whisper weights expire after 45 seconds without use; disabling voice releases Whisper weights after any active decode finishes. A later verification may need to reload its model. Character atlases use display-size and DPI-aware texture buckets instead of full-size textures for small heads. No accounts, speech models on disk, or character assets are removed.

### Compact material UI

Expanded pages use a shared 420 x 310 logical-pixel shell (bounded by screen size). Long settings and asset lists scroll inside it. During open/close, the native HWND changes size only at transition boundaries; acrylic is suspended during the morph and restored after settling. An explicit physical-pixel Win32 region clips both lower corners. Liquid glass adds a GPU specular bevel over the native backdrop, with independent reflection, tint, and Off/Soft/Frosted blur controls; it does not capture or refract desktop screenshots.

Binance lives in the customizable bottom dock beside messengers; Spot and USD-M Futures remain read-only. The compact view shows real balance/positions, PnL and asset allocation, without fabricated historical charts.

Validation: tools/check_material_ui.py exercises the common layout, 3 languages, synthetic Spot/Futures rows, native rounded region and open/close frame timing. Character mouth review covered all 14 skins at four opening levels; the mouth uses elongated warm lips rather than a black circle.
