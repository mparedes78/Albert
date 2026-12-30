# POC-001-F-R1 — Adaptive capture, optional read-only auto-confirmation

## Objective

Reduce fixed seven-second capture delay and diagnose intermittent failures,
while preserving explicit microphone activation and deterministic action
authorization. The previous target failures are documented, but their root
cause was not proven. R1 is a corrective design hypothesis, not a claim
that all capture failures are resolved.

## Architecture and constraints

Enter -> local WSLg RDPSource -> bounded FFmpeg PCM stream -> energy-based
endpoint detector -> local Whisper -> transcript -> confirmation/policy ->
existing core -> optional Piper. No continuous monitoring, wake word, new
model, network endpoint for STT, recording file, or authentication by voice.

The detector consumes 20 ms mono 16 kHz signed PCM frames, with a fixed
RMS threshold of 140, three consecutive loud frames to start, 300 ms
pre-roll, 4 s initial-silence limit, 1.1 s trailing-silence endpoint and
12 s maximum capture duration. These are initial engineering parameters,
not measured optimal thresholds. Ambient noise or quiet speech can
cause false endpoints or no detection. Wall-clock deadline is 20 s after
source preflight; cleanup waits are bounded separately. Read from a
subprocess pipe in bounded chunks; terminate and reap only the owned
FFmpeg process, escalating to kill on wait timeout. A partial final frame
near the maximum duration may be ignored; clipped commands require explicit
confirmation. A source or process failure returns a diagnostic reason with
no automatic second recording. The old fixed capture helper remains for
offline regression comparison; normal microphone input now uses adaptive
capture. Accepted PCM ceiling increases to 384000 bytes.

## User-controlled authorization

Default transcript confirmation remains unchanged. Optional --voice-auto
requires --mic and allows immediate dispatch only if the explicit capture
ended with SPEECH_END, the transcript starts with Albert, the independent
token checks reject negation and mutation terms, and the deterministic
legacy interpreter identifies hardware.status or research.exchange-rate.
No LLM-only decision authorizes auto-confirmation. Media and truncated
requests still require explicit confirmation. The policy is a narrow POC
allowlist, not an identity/authentication or comprehensive language policy.

Optional --metrics displays elapsed milliseconds for capture, captured
audio duration, transcription, LLM, individual agent, dispatch, and speech
calls when exercised. Dispatch includes nested announcements and agent
timing, so these values are not additive. No transcript or raw audio saved
by the metrics path. No change to EXP-002 formal outcomes.

## Tests and acceptance

13 new offline tests: silence, speech endpoint, short pauses, maximum
duration, chunk splitting and cap, source unavailable, real synthetic pipe
child cleanup, early EOF, read-only policy, automatic read-only dispatch
and metrics, media confirmation, and cutoff confirmation.
121 total development tests passed. The synthetic pipe test exercises the
local child lifecycle but does not establish Windows/WSLg cleanup.

Target:
```bash
python3 -B -m unittest -q
python3 -B stt_agent.py
python3 -B albert.py --llm --speak --voice piper --mic --voice-auto --metrics --interactive
```

Acceptance: repeat several short and longer spoken commands; confirm
endpoint behavior, capture reason, observed spoken results, no unauthorized
automated media launch, and explicit failure with no dispatch on silence
or failed capture. Assess latency and detection quality from the displayed
measurements. Target regression and live adaptive capture are pending.
No new runtime dependencies.
