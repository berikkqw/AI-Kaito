# OpenJarvis integration

Source: https://github.com/open-jarvis/OpenJarvis
Pinned commit: `13706f2b5b5ba6cac9ad31bc575d9e115213784f`.
License: Apache-2.0, retained in `doai/vendor/openjarvis/LICENSE`.
`UPSTREAM.json` records the original paths and SHA-256 of downloaded files.

## Active paths

- Local wake/command transcription loads Faster-Whisper through the vendored
  `FasterWhisperBackend`: lazy model cache and supported compute-type selection.
  Kaito's adapter uses installed model files only and passes audio samples in RAM.
  Raw segment confidence remains available to the existing Kazakh/Russian checks.
- Ollama tool-capable text conversations and Claude/Codex CLI host-tool
  conversations use OpenJarvis `OrchestratorAgent`'s actual multi-turn loop.
  Tools run sequentially, with up to 12 model turns. A failed action skips the
  remainder of its batch; a later turn can propose a corrected plan.
- CLI adapters accept existing JSON actions, batches of up to eight calls, and
  OpenJarvis TOOL/INPUT/FINAL_ANSWER responses. Tool output is untrusted data.
- Kaito's dispatcher still validates tool schemas, requests existing approvals,
  observes cancellation, remembers denials, and deduplicates selected mutations.

## Modifications to upstream files

Imports and registry decorators were replaced with a small Kaito compatibility
layer. The structured mode requires an explicit prompt instead of importing
OpenJarvis training packages. The speech backend accepts local model constructor
options and exposes raw RAM-sample transcription. Upstream source is not claimed
to be unmodified. `compat.py`, `jarvis_runtime.py` and `jarvis_speech.py` are Kaito
adapters, not copied upstream modules.

## Boundaries

This is an integration of two modules, not the complete OpenJarvis repository.
Training pipelines, benchmark servers and unrestricted shell tools are not
bundled. Existing native Anthropic/OpenAI-compatible tool loops, visual-analysis
restrictions, echo filtering, wake-word verification, microphone selection and
TTS remain Kaito implementations. Ordinary speech does not interrupt TTS;
explicit stop words retain their existing behavior.

Whisper weights were not trained or replaced. Copying this runtime cannot
guarantee accurate Kazakh recognition or recognition through loud music.
Automated tests exercise simulated actions and local model loading; a live
microphone test with the user is still required to measure recognition quality.
