# POC-001-G2 — Resident local ASR and native endpoint experiment

## Objective and hypothesis

Separate user speaking duration and response playback duration from
machine latency. A session-resident Parakeet process and native
energy endpoint may remove repeated loading and fixed-window delay.
G1 owner-reported: four requests with correct apparent intent, three
leading Albert addresses, two cancellations, one unaddressed refusal,
one authorized public YouTube search launch accepted by Windows.
No playback confirmation. ASR latencies 1816/1895/1737/2234 ms; worker
peak RSS 925429760 bytes. Preliminary only; G formal candidate trials
not complete. EXP-002 formal outcome unchanged.

## Architecture and resource constraints

Optional --stt-resident loads Parakeet once in a single WSL child with
four CPU threads, fixed model files and private anonymous pipes. Length
prefixed PCM requests (maximum 12 seconds, 16 kHz mono int16), bounded
JSON responses, 45-second startup/request deadlines. No network server,
audio persistence, process-wide service, or automatic retry. On exit,
close and reap the owned child; no target cleanup proof until measured.
Worker peak RSS is lifetime high-water mark, not per-request instantaneous
memory. Existing cold path remains default.

Optional --mic-endpoint uses a separate native Windows worker, preserving
the original fixed capture path. Energy threshold 300 RMS at the native
sample rate, 20 ms frames, 60 ms above threshold to start, 1.1 s quiet
frames to end, 4 s wait for speech, 12 s total maximum. Capture uses full
bounded audio including initial and final silence; no speech trimming.
Native worker outputs bounded WAV and endpoint metadata to WSL, resampled
in memory by existing FFmpeg. Energy is not semantic voice detection;
background noise, pauses, multichannel mixing and device startup may
cause errors. Parent timeouts are not proof of Windows child cleanup
under interop interruption. Press Enter explicitly for each capture,
wait briefly for the microphone to open, then speak. No continuous
listening or authentication claim. Existing activation and manual
confirmation unchanged even with --voice-auto. No agent changes.

## Metrics and acceptance

- stt_model_load_ms: one-time readiness handshake including import/load.
- capture_ms: total native launch, captured audio and conversion time.
- audio_ms: captured window duration, includes user speech and silence.
- endpoint_quiet_ms: observed quiet-frame duration, not exact time from
  actual end of human speech.
- transcription_ms: resident request round trip (or cold worker latency).
- worker_peak_rss_bytes: worker lifetime high-water mark on Linux.
- speech_ms: total current synthesizer/playback call; not time to first
  audio. Exact speech-end to first audible response requires a future
  instrumented audio-boundary measurement; manual confirmation delay is
  excluded from machine evaluation.

Run fixed/resident first, then adaptive/resident (same mic/volume).
Repeat the three G1 utterances five times each and five silent trials;
test a pause inside longer request, and confirm cancellation and
unaddressed handling. Candidate: at least 13/15 intended commands,
no unintended dispatch, no invented commands from silent trials,
endpoint after a natural pause without truncated requests, resident
median recognition below cold baseline; target under 1 second is a
hypothesis, not a guaranteed threshold. Record sampled guest RAM,
worker peak RSS and capture times. No measured continuous VAD or warm
resource fit yet. Model loads once per session; process termination
tested with simulated child in development.
Offline tests: 182/182 PASS (11 added). Native endpoint/actual resident
inference on target: NOT RUN. No reduction in spoken response content.
