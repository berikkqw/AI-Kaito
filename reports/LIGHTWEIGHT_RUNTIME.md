# Runtime resource changes — 2026-11-16

- Windows media polling: 300 ms during visible playback, 1 s visible/paused,
  1.5 s hidden/playing, 3 s hidden/idle. Hidden idle calls fall by 90% relative
  to the previous 300 ms schedule. Yandex MediaSession push events remain intact.
- Music list artwork decodes at 84×84, small transport artwork at 48×48,
  larger optional cover at 250×250, rather than unbounded source dimensions.
- Idle general/media worker threads expire after 10/5 seconds. Active jobs are
  not terminated, and long-running microphone capture is preserved.
- Local Whisper CPU workers reduced from four to two. This limits speech CPU
  parallelism but can increase recognition latency on longer phrases.

50 relevant tests passed. Two legacy Ollama integration tests fail because
Ollama was previously removed; these are unrelated to this change and excluded
from the focused rerun. Native music-window checks passed (hide/restore, track
and cover changes, pause animation) with no QML warnings. Frozen startup passed.

Resource observations are not a controlled before/after benchmark. The original
process had ~145 MiB resident before restart; after restarting with local voice
initialization, resident memory varied ~569–931 MiB and private memory reached
~1321 MiB. Speech models still have a material memory cost. Do not claim an
overall percentage RAM reduction or guaranteed absence of freezes from these
samples. Polling reduction and bounded cover decoding are deterministic changes.

Final installed executable restarted successfully (PID 35832, responding). Initial post-start sample: 566.6 MiB resident, 986.9 MiB private, 17.8% of one CPU core over five seconds; not a matched workload benchmark.
