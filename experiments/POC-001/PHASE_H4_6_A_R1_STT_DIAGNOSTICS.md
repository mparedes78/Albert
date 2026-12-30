# POC-001-H4.6-A-R1 — Pre-routing STT diagnostics

## Objective and evidence

Owner reports that phrases such as "sí Albert" and non-addressed speech
are not visible in the active CLI. H4.6-A logs accepted conversational
turns after recipient filtering and review diagnostics only while an
offer is pending. This hides valid STT results ignored by the router.
Hypothesis: displaying the recognition result before filtering and
recording independent routing decisions makes capture and routing
failures distinguishable. It does not change recognition or authorization.

## Implementation and privacy

Reuse existing --dry-run --review-debug. Emit [stt-debug] context, capture
status, reason and transcript immediately after every listener return,
before validity, recipient or review filtering; then emit the routing
decision. An ignored result must never reach the LLM or dialogue history.
The existing review_debug remains unchanged. With --report, append a
capture_debug section with the sequence, recognition result, routing
context, capture route and timing. The capture log includes missing
speech/failed capture and stop requests. It also exposes ambient speech.
Text is opt-in, local, dry-run only; normal mode excludes ambient text
and reports omit both diagnostic sections. No audio is stored. Review
the debug JSON for personal/third-party information before sharing.
Records capped at 256, text at 512 characters, truncation disclosed.
The console prints each completed listener return, not partial streaming
ASR or speech during playback, when the microphone is closed.
No changes to wake-prefix order, confirmation grammar, model, agent
scope, or microphone. "Sí Albert" is still not an addressed acceptance
under the current prefix grammar.

## Acceptance and evidence

Offline fixtures verify that unaddressed transcriptions and NO_SPEECH
appear separately, routes are recorded before the dialogue model, one
synthetic dispatch follows the valid review, stop and review capture rows
are retained, normal privacy preserved, and report bounds enforced.
Full suite 446/446 passed. MAXIOMEN retest NOT RUN. Target: speak an
unaddressed phrase, a request, a review reply and stop; inspect
[stt-debug] and h46ar1- JSON. H4.6-A target acceptance and earlier
retry-validation remain pending. No new dependency or model; CPU/RSS
overhead unmeasured, bounded record storage. EXP-002 status unchanged.
