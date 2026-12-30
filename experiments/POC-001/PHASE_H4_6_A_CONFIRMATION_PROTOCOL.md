# POC-001-H4.6-A — Natural addressed confirmation

## Objective and evidence

H4.5-R4 demonstrated a valid addressed confirmation and one synthetic
dispatch on MAXIOMEN. The owner interrupted the result announcement,
explaining the missing completed turn. The earlier deliberate recovery
test was unsuccessful under R3 ("tři" for a spoken yes); R4 recovery
passed offline but has not yet been validated in a target retry.
H4.6-A is an incremental revision, not full acceptance of H4.5.

Hypothesis: a short, contextual, deterministic confirmation grammar
reduces user effort without delegating authorization to the LLM.

## Requirements and architecture

Versioned active-review grammar 1.0 in review_protocol.py. Supported
addressed affirmatives include "Albert, sí", "Albert, confirmo",
"Albert, adelante", "Albert, de acuerdo" and the previous exact variants.
"Albert, no" cancels; bare negative retains conservative cancellation.
Bare affirmative, question or conflicting/extra words cannot authorize.
The parser validates the complete transcript, retaining non-Spanish
script and symbol boundaries rather than silently stripping them.
Ordinary case, accent and permitted punctuation variation is supported.
The existing wake-prefix registry is reused. No fuzzy yes/no match.
Unknown brief fragments remain eligible for one bounded reprompt; other
unrelated phrases revoke. Existing offer revision, original deadline,
one-shot authorization and correction policies remain in force.
No new actions, providers, LLM prompts, ASR model or resource dependencies.
All operations still require confirmation; policy by intent is deferred
to H4.6-B for owner review.

The active frontend speaks the validated plan preview and natural choices
"Decí Albert, sí o Albert, no." It does not read CLI syntax. The full
preview is retained, not truncated into a different proposal. The shorter
response is not presumed to improve ASR accuracy or actual output latency.
The prompt repeats the pending preview on a retry.

Reports use prefix h46a- and identify review_protocol_version 1.0.
Opt-in dry-run review debug remains available with text and preview.
An interruption during announcement records an INTERRUPTED speech status
and session end distinct from completed playback; dispatch outcome remains
separate. On interruption during executor, the outcome is marked
INTERRUPTED, not retried or inferred successful. No record is guaranteed
after a process kill or storage failure.

## Acceptance and evidence

Offline tests: exact Spanish variants, all prior accepted forms, hostile
or ambiguous punctuation and mixed scripts, bare affirmative, addressed
negative, unknown fragment recovery, duplicate confirmation, full
spoken preview, interrupted result and retry. Existing suites retained;
one spoken-prompt assertion updated to the new intentional instruction.
Full offline suite: 442/442 passed. Installer applied and idempotence
checked against R4 baseline; target dry-run NOT RUN.

Target test matrix:
1. Complete request + "Albert, sí": one synthetic dispatch, one offer.
2. Complete request + "Albert, no": zero synthetic dispatches.
3. Complete request + bare "sí" (or short unknown ASR fragment) + "Albert,
   sí": same proposal, one retry within existing deadline, one dispatch.
4. Duplicate addressed affirmative after completion: no additional dispatch.
5. Stop via "Albert, deja de escuchar"; inspect report/debug. The earlier R4
   recovery gap must be covered by case 3 before closure.

Inspect exact ASR text when a test fails; do not expand authorization based
on a mistranscription. Confirm audibility manually; no actual provider
execution during dry-run. No extra model or hardware; resource and latency
measurements on target pending. This phase doesn't modify EXP-002 outcomes.
