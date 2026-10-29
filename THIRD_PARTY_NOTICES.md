# Third-party components

The Do AI island, icons, QML mascot and animations are original project code. No Coucou source, images, icons or mascot assets were copied. The layout was implemented from the user's written requirements.

The Windows build includes Python, Qt/PySide6 and Shiboken, Anthropic's Python SDK, keyring, NumPy, faster-whisper, CTranslate2, PyAV/FFmpeg, ONNX Runtime, sounddevice/PortAudio, Hugging Face client libraries, pycaw/comtypes, PyWinRT, psutil and their dependencies. Each remains under its own upstream license.

Wheel-supplied license texts and a version/license inventory are included in `licenses/` beside the executable. `python tools/collect_licenses.py` refreshes these notices from the installed wheels. The inventory also includes development dependencies present in the local build environment; inclusion in that inventory does not imply every package is loaded at runtime.

Qt libraries are dynamically linked and remain separate in `_internal/`. Keep the supplied Qt notices with the distribution. Windows Segoe UI fonts are used from the operating system and are not redistributed. The optional Whisper model is supplied separately in `models/whisper-base`; retain its upstream model license when distributing it. Ollama and its models are separate installations.

This project has no affiliation with Anthropic, Microsoft, Qt or Coucou. The unsigned local executable is a development build, not an authenticated public release.
