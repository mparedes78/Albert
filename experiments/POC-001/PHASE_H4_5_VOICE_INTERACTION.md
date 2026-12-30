# POC-001-H4.5 — Voice Interaction Integration

## Objective and hypothesis
Integrate the H4.4 revision-bound intent lifecycle into foreground active
voice interaction. The hypothesis is that deterministic clarification,
correction and confirmation can be reused across the text and speech channels
without expanding agent permissions or changing the speech engines.

## Predecessor evidence
Owner-provided H44_results.json: 18/18 scripted turns passed, 7/7 schema
calls valid, no transport errors and zero real agents executed. Qwen3 8B.
Cold classification 6350 ms; median of the remaining six model-backed turns
346 ms. The eleven deterministic/no-model turns reported 0 ms after rounding.
This is a bounded synthetic-dispatch test, not a formal EXP-002 result.

## Requirements and implementation
Use existing native Windows microphone capture, adaptive endpoint, resident
Parakeet, local Qwen3 and synchronous Piper. Retain H4.4 core and independent
authorization. The active frontend accepts explicit addressed corrections
("Albert, mejor Queen") and addressed cancellation ("Albert, cancelá").
A correction is not confirmation. Full-word, addressed, non-question
affirmative phrases use the existing exact confirmation policy. Ambient
affirmatives, ambiguous or truncated captures, expiry and invalid corrections
must not dispatch. The updated offer gets a new bounded confirmation window.
A repeated confirmation with no offer does not reach the model. Stop utterance
and Ctrl+C close the session; capture is not concurrent with dialogue/playback.
If speech output was requested and the preview playback fails or becomes
unavailable, revoke the offer and prevent subsequent voice confirmation until
the session is restarted. Successful playback API return is not proof that
the user actually heard it. The push-to-talk frontend is unchanged.

Add --dry-run to the existing active command to replace real dispatch with a
synthetic result. Without that option the same existing authorized agents are
used. Add optional --report to write numeric timings, bounded turn categories,
capture and dispatch counts/statuses, and at most 256 rows as a private local
JSON under the user's Linux home. No audio, transcripts, queries, model
prompts, account identifiers or agent result texts in the report. Console
output still displays the recognized requests and agent responses. Manual
review of audibility, recognized text and external effects is essential.
post_capture_ms starts at listener return (STT has already finished);
turn_wall_ms includes the input waiting time, capture, recognition, dialogue
and playback. Neither is an exact acoustic end-of-utterance latency.
Capture metrics include worker RSS, not full system memory.

## Target acceptance plan
First run python3 -B active_conversation.py --device 1 --speak --metrics
--dry-run --report with native Ollama up. Speak only after the readiness
message. Scenario A: "Albert, quiero escuchar música"; respond "Ramones";
after preview say "Albert, mejor Queen"; verify new preview says Queen;
"Albert, confirmo"; then repeat confirmation, which must not dispatch.
Scenario B: "Albert, dame la cotización del dólar"; wait for preview;
"Albert, cancelá"; verify no dispatch. Finish "Albert, deja de escuchar".
Expected: one simulated dispatch, no real dispatch, no duplicate confirmation,
corrected preview and observable cancellation, audible prompts. If a capture
or interpretation fails, record it instead of treating results as accepted.
Review opt-in report and owner observations before a second real-agent smoke
(mainly hardware/read-only, then public YouTube search if requested).
Do not claim actual media playback or authenticated account access.

## Evidence and resource constraints
Offline: 390/390 tests, including 12 new tests for routing, full active-loop
fixtures, correction/cancellation, expiry, failed playback, dry-run and
privacy/report bounds. Target microphone, speech and actual agents NOT RUN.
No new dependency, changed model or increased token budget; one foreground
loop. No speaker identification, persistent background wake service or
hands-free authentication claim. No implementation of RES-002.12 or change
to EXP-002 formal outcome.
