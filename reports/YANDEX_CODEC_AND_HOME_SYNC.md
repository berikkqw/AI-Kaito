# Confirmed Yandex codec fix and home synchronization — 2026-11-16

The earlier attribution of the liked track failure solely to Plus was incorrect.
The authenticated server supplied a file, but selected HE-AAC/MP4. The bundled
WebEngine reports no AAC support; MP3 is supported. Merely rewriting a signed
request failed, so that diagnostic approach was discarded.

The compatibility adapter narrowly selects MP3 when the official player
serializes its known audio-codec list, before the player's own request signing.
Server authentication, authorization and subscription checks remain unchanged;
no signed URL, encryption key or credential is extracted or stored. The adapter
is skipped on AAC-capable builds. Unrelated array joins retain normal behavior.

Live checks using the existing account confirmed:
- First search track: playing, cover present, 232.097958 seconds; pause propagated.
- Previously failing second track: playing, cover present, 119.457958 seconds;
  pause propagated.
- Original liked track: playing, cover present, 204.930583 seconds. A brief
  unmuted check reported recentlyAudible=true, followed by successful pause.

Home now has an album-cover image. MediaSession metadata, playback and timeline
changes publish a small event to Python immediately; periodic polling remains a
fallback. UI checks verified replacing both title and cover across tracks, and
musicListening=false/musicPhase=0 on pause. Generic Plus marketing text is no
longer treated as proof that track playback is restricted. Only the explicit
collection access prompt retains its collection-specific notice.

19 unit tests passed; native QML checks passed without warnings. Local browser
checks covered codec negotiation, unchanged normal array behavior, immediate
media events, pause/seek, stale-cover clearing and paused-page freeze/resume.
