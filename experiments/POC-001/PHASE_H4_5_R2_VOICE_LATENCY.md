# POC-001-H4.5-R2 — Voice Latency Decomposition

## Objective and hypothesis

Separate computational latency, playback latency, and utterance duration.
H4.5-R1's speech_ms combines synthesis and synchronous playback and therefore
cannot establish either synthesis cost or time to first audible response.
The owner-reported H4.5-R1 sample contained three completed spoken turns and
one synthetic dispatch; median combined speech time was 7010 ms. This is
not a computational benchmark.

## Scope and architecture

Reuse Piper, SoundPlayer, Parakeet, and the existing foreground conversation.
A typed timing result wraps the existing Piper synthesis and instruments a
fixed native playback script with a Stopwatch. The legacy boolean speaker
API remains unchanged. No changes to authorization, device access, prompts,
model selection or actions. Audio remains in memory. No new dependencies.

## Metric contract (schema version 2)

All durations are integer milliseconds; null means unavailable.
- capture_ms: existing capture wall time, including microphone startup,
  speech, endpoint wait and return overhead.
- endpoint_quiet_ms: reported quiet interval used by the endpoint detector
  on SPEECH_END, not an independent acoustic timestamp.
- capture_return_to_transcript_ms: capture-adapter return through recognition
  result preparation, including IPC and preprocessing; excludes capture.
- transcription_ms: existing recognition worker measurement.
- dialogue_ms: session handling, including dispatch when applicable.
- tts_synthesis_ms: Piper synthesis call wall time including worker startup,
  generation, transfer and WAV validation; not pure neural inference.
- wav_duration_ms: sample count divided by sample rate, rounded; not
  measured speaker-on time.
- playback_wall_ms: playback wrapper wall time including validation, native
  process startup, transfer, loading, PlaySync, and process return.
- native_prepare_ms: native stopwatch start to just before PlaySync; excludes
  Windows process startup.
- native_play_sync_ms: elapsed native PlaySync API call. API completion is
  not proof of audibility.
- speech_ms: legacy combined response formatting, synthesis and playback
  interval; NOT computational latency.
- post_capture_ms: listener return (recognition already complete) to response
  return. On cancellation without a heard record it is the revocation interval.
- post_capture_to_playback_invocation_ms: from listener return to entry into
  the playback wrapper; a software milestone before native playback, not
  the beginning of audible output.
- post_capture_to_play_sync_call_upper_proxy_ms: post_capture_ms minus native
  PlaySync wall time; conservative software preparation proxy that still
  includes post-call cleanup/transfer and rounding. It is not a proven
  acoustic bound or exact PlaySync start timestamp. Only reported if
  synchronous completion and consistent timing exist.
- turn_wall_ms: listening through response completion, including speech.
- time_to_first_audio_ms: always null; no acoustic output instrumentation.

Do not sum nested intervals or subtract WAV duration to estimate compute.
Measure actual speech-end-to-audible-output in a future loopback/acoustic
experiment with explicit consent and an independently synchronized reference.

## Tests and acceptance

Offline deterministic fixtures: synthesis/playback separation, exact PCM
duration, fixed playback command, malformed/missing native markers, failure
and timeout handling, active-loop timing, legacy speaker, privacy allowlist.
Full offline suite: 417/417 passed.
Target acceptance: at least three spoken turns with short and longer replies;
nonnegative timings, distinct synthesis and playback fields, valid native
markers, audible responses confirmed by owner, no real dispatch in dry-run,
no raw audio/transcript in report. Timing metrics alone do not certify voice
interaction. On native timing failure, record null rather than substitute
or assume zero.

## Resource consumption and evidence

No additional model or persistent audio. One bounded numeric marker per
playback and additional numeric metrics per bounded report row. Native
CPU, RSS and acoustic performance on MAXIOMEN have not been measured for
this revision. Target smoke and acceptance NOT RUN. EXP-002 formal status
unchanged. H4.5-R1 target acceptance remains partial.
