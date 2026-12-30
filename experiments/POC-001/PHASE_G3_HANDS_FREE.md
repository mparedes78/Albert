# POC-001-G3 — Opt-in hands-free voice session

## Objective and evidence

Eliminate Enter before each request while retaining deterministic
authorization. G2-R1 owner report: five consecutive successful captures,
zero startup-discarded blocks, one incomplete leading address when the
owner spoke before readiness; Parakeet warm times 210/81/90/87/68 ms.
Owner confirmed intent comprehension. Minimum six-capture and post-idle
retest for BUG-G2-001 still pending. EXP-002 outcome unchanged.

## Architecture and privacy constraints

Explicit --hands-free with --stt-resident --mic-endpoint selects local
native capture. The microphone is open during a listening window only,
including waiting between speech onset and endpoint; after an utterance,
close the native stream before decoding, confirmation, action, or TTS.
Start a new listening window after response completion or cancellation.
No listening during confirmation or assistant speech. Hardware startup
and reopen gaps remain. This is not an always-on device service or a
dedicated wake-word detector. All energy-triggered utterances in the
active window are transcribed locally; discard text if not addressed to
Albert and do not display it. No audio persistence or network ASR.
"Albert" must be the leading address in the same utterance; no identity
authentication or separate wake-only stage.

Use a 500 ms bounded rolling pre-roll during idle, 60 ms energy onset,
1.1 s trailing quiet, 12 s maximum retained utterance, 60 s idle limit.
After idle limit or capture/model error pause hands-free and return to
manual input; type "activar escucha" to rearm explicitly. Saying
"Albert, deja de escuchar" pauses the mode without dispatch; Ctrl+C
ends session. Existing manual typed/Enter path remains. Native stream
uses the R1 startup readiness handshake and categorized errors.
Cancellation pipe EOF requests native stop and parent attempts cleanup;
native hardware closure under WSL interop interruption not proven.
Active capture window is bounded even if cancellation is delayed.
No action on incomplete max-duration capture. Mandatory keyboard
confirmation for all Parakeet dispatch even with --voice-auto. Voice
confirmation, always-on hardware keyword spotting, speaker verification
and robust neural VAD are deferred.

## Metrics, test plan and acceptance

Retain model load time, worker lifetime peak RSS, capture and warm
recognition time. Capture duration includes idle time; do not treat
it as inference latency. Verify mic indicator and no live capture during
confirmation and TTS; say unrelated phrases with no dispatch or text
display; say three addressed utterances (YouTube, dollar, RAM); cancel one
and confirm one; test voice pause, explicit rearm, 60-second idle timeout,
Ctrl+C and post-idle behavior. Repeat G baseline and record failures;
no unsolicited actions, no persisted audio, no response without
confirmation. Confirm actual Windows cleanup under interruption before
claiming that behavior. Ten new offline tests (198/198 PASS); actual
Windows native hands-free capture, audio playback and resource use are
NOT RUN in development. No formal EXP-002 acceptance change.
