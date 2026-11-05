# Do AI 0.47.0

- Wake capture and automatic command capture use the existing local EchoGate with a WASAPI playback reference. Matched output is removed before speech detection and transcription; render audio stays in RAM.
- If the output reference cannot be opened, speech/noise filtering remains available and the limitation is logged. This is not speaker verification or full acoustic echo cancellation.
- Wake endpoint silence reduced from 360 to 260 ms, retaining pre-roll and the existing unprompted name verification and cached acknowledgement.
- No voice enrollment, speaker profile or new network audio service added.
- Tests exercise scaled playback rejection, preservation of independent input, missing-reference fallback and existing wake/acknowledgement behavior. Live room acoustics still require user testing.
