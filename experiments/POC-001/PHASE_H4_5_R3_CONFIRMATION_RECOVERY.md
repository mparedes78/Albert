# POC-001-H4.5-R3 — Bounded confirmation recovery

## Objective and evidence

H4.5-R2 owner run (H45R2_results.json): 417/417 offline tests; six recorded
captures (five TRANSCRIBED, one NO_SPEECH), two offers, one cancellation,
one synthetic dispatch, zero dispatch failures. The owner reports having
spoken both confirmations. The first was observed as NO_SPEECH, although
endpoint capture reported 1240 ms audio and SPEECH_END; no valid text was
made available to confirmation routing. The second was transcribed as
"Albert confirmó." and accepted. The user had to repeat the original request.
This is a failed first-attempt interaction, not proof of a classifier defect
or a microphone fault. The underlying recognition issue remains unresolved.
The timing instrumentation returned valid fields, six successful playback
API calls, and no acoustic measurement. H4.5-R2 functional acceptance is
not met.

## Hypothesis and constraints

A bounded retry against an unchanged proposal can recover from missing or
review-like ambiguous transcription without forcing the user to repeat the
request. Preserve explicit authorization, exact review routing, revision
binding, original expiry, cancellation and one-shot dispatch.
No model, prompt, microphone, agent capability or infrastructure changes.

## Architecture and implementation

The active review state may offer one retry within the original 20-second
review window, also bounded by the core offer deadline:
- NO_SPEECH after SPEECH_END: retain the same offer; request a fresh confirmation.
- Narrow review-like fragments without an unequivocal addressed confirmation:
  retain and reprompt once. No fragment authorizes a dispatch.
- Explicit cancellation, conflicting or unrelated commands, incomplete
  capture, backend failure, failed prompt playback, second failed review,
  or expiry: revoke. Explicit correction still uses existing revision
  replacement policy and a new bounded review window.
- Exact existing addressed affirmative: route to the existing core, which
  must still check authorization, revision and expiry.
- Never retry or dispatch an action automatically; never extend an existing
  offer deadline. No additional hardware or dependencies.

The opt-in report retains bounded per-turn capture status and enumerated
review decision counts. ACCEPTED denotes an affirmative routed to the core,
not proof of dispatch; dispatch counters remain separate. Diagnostic console
output includes status, capture reason, transcript and decision only with
--review-debug in dry-run. No transcript or raw audio is saved in reports.

## Acceptance tests

Offline: reproduce the owner sequence using NO_SPEECH followed by an exact
addressed confirmation, verify one model call, immutable offer identity,
one dispatch and no duplicate. Exercise expiry, exhaustion, negative,
unrelated speech, incomplete capture, playback failure and privacy.
Full suite: 426/426 tests passed. Target dry-run: first failed confirmation
should retain offer, next valid confirmation should dispatch one fixture
without repeating original query. Also verify cancellation, timeout and
duplicate confirmation cannot dispatch. Target validation NOT RUN.
The retry is not a recognition accuracy improvement; it mitigates its
observed consequence. Resource overhead is at most one extra capture and
reprompt within the existing deadline per offer. No new resident model.
Measured target resource cost pending. EXP-002 formal status unchanged.
