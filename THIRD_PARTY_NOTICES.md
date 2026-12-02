# Third-party components

OpenJarvis speech and OrchestratorAgent source is adapted under Apache-2.0 from
https://github.com/open-jarvis/OpenJarvis, commit
`13706f2b5b5ba6cac9ad31bc575d9e115213784f`. Its license and source hashes are in
`doai/vendor/openjarvis/`; modifications and active integrations are documented
in `docs/OPENJARVIS.md`. Distribution notices are in `licenses/openjarvis/`.

Do AI 0.30 adds the unmodified pymobiledevice3 11.49.1 SDK (GPL-3.0) and its pinned dependencies in the isolated `iphone-runtime` folder. Upstream source, exact installed versions, setup and supported access are documented in `third_party/iphone-runtime/`; the release preserves package source files, supplied licenses and a separate inventory in `licenses/iphone-runtime`. Apple drivers are supplied by Apple and are not bundled. Do AI is not affiliated with Apple or 3uTools.

The 13 anime head portraits were supplied by the user; transparent background variants were prepared for this local application. Character names and underlying designs belong to their respective rights holders. Original user images remain separate from the transparent runtime PNGs; no affiliation or endorsement is implied.

Do AI 0.21 adds Qt WebEngine (Chromium) for user-operated web chats. Its libraries, helper process and resources remain separate in `_internal/PySide6/`. Qt wheel license texts are collected into `licenses/`; Chromium third-party credits are also provided by the engine's built-in `chrome://credits` page. WhatsApp, Telegram and Instagram content and sessions are loaded from their respective services and are not bundled with Do AI.

Do AI 0.13 includes the OpenVoice V2 conversion model and a subset of the MIT-licensed OpenVoice source (Copyright 2024 MyShell.ai). The original notice is in `voice_engine/vendor/openvoice/LICENSE` and `voice-runtime/engine/vendor/openvoice/LICENSE`. `voice_engine/worker.py` adapts the public OpenVoice spectrogram and conversion procedure. Source commits, model revisions and file hashes are recorded in `voice_engine/sources.json`.

The optional local speech runtime includes Meta's `facebook/mms-tts-kaz`, `facebook/mms-tts-rus` and `facebook/mms-tts-eng` models. These weights are licensed **CC-BY-NC 4.0** (noncommercial use); their original model cards and attribution accompany each model under `voice-runtime/models/`. It also includes Python, CPU PyTorch, Transformers, SciPy, NumPy, SoundFile/libsndfile and their dependencies; license texts remain beside those packages. These model licenses do not change the licenses of the rest of the application.

Do AI 0.11 adapts the Windows panel layout and plan-monitoring approach from the user-supplied Coucou 0.5.5 source archive. Coucou's source is MIT licensed, Copyright (c) 2026 Louis Raillé; its full notice is included in third_party/coucou/LICENSE and in licenses/coucou/LICENSE in the distribution. The reference files were windows/src/core/layout.ts, windows/src/core/plan.ts, windows/src-tauri/src/codex_plan.rs and windows/src/style.css.

Do AI's vector icons, Orbit/Seed/Ribbon/Cat/Ghost/Moth/Nova mascots and animations remain original project assets. Coucou's separately licensed Mochi character, name, appearance, artwork, sounds and animations are not included.

The Windows build includes Python, Qt/PySide6 and Shiboken, Anthropic's Python SDK, keyring, NumPy, faster-whisper, CTranslate2, PyAV/FFmpeg, ONNX Runtime, sounddevice/PortAudio, Hugging Face client libraries, pycaw/comtypes, PyWinRT, psutil and their dependencies. Each remains under its own upstream license.

Wheel-supplied license texts and a version/license inventory are included in `licenses/` beside the executable. `python tools/collect_licenses.py` refreshes these notices from the installed wheels. The inventory also includes development dependencies present in the local build environment; inclusion in that inventory does not imply every package is loaded at runtime.

Qt libraries are dynamically linked and remain separate in `_internal/`. Keep the supplied Qt notices with the distribution. Windows Segoe UI fonts are used from the operating system and are not redistributed. The optional Whisper model is supplied separately in `models/whisper-base`; retain its upstream model license when distributing it. Ollama and its models are separate installations.

This project has no affiliation with Anthropic, Microsoft, Qt or Coucou. The unsigned local executable is a development build, not an authenticated public release.

The optional internet radio entries link to public SomaFM playlists for external media players. Do AI does not bundle their broadcasts or artwork; streams are requested only on Play. Station names identify their respective broadcaster.

## Offline Kazakh recognition (0.18)

Vosk API 0.3.45 and the unmodified vosk-model-small-kz-0.42 model are used under Apache-2.0. The license, upstream corpus acknowledgements, download URL and archive SHA-256 are preserved in third_party/vosk-kazakh and the packaged licenses/vosk-kazakh folder. Official model listing: https://alphacephei.com/vosk/models . Speech activity detection uses the Silero model already distributed by faster-whisper; its existing dependency notices remain included. Public evaluation samples are not part of the application distribution.

Whisper-small multilingual weights, converted by Systran, are distributed under the upstream Whisper MIT license. See third_party/whisper-small (packaged licenses/whisper-small) for model provenance and pinned hashes. The optional GPU path reuses an existing CUDA installation; no NVIDIA binaries or drivers are redistributed.

Do AI 0.22 uses the MIT-licensed GOWA v9.8.0 executable as a separate native WhatsApp gateway; its full license and verified release hashes are in licenses/gowa. Telegram uses Telethon, and Instagram uses the experimental unofficial instagrapi client; supplied Python-package notices are included in licenses/. The native messenger interface no longer embeds Qt WebEngine. These integrations are not affiliated with WhatsApp, Telegram or Instagram.
