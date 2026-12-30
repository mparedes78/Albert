# POC-001-H4.5-R4 — Unknown review fragments and opt-in diagnostics

## Evidence and objective

H4.5-R3 target normal-path dry-run: one accepted confirmation, one synthetic
dispatch, zero dispatch failures. The deliberate recovery test was unsuccessful:
H45R3_retry_results.json contains AMBIGUOUS_REVOKED, CANCELLED, NO_PENDING and
zero dispatches. Owner console evidence identifies the ASR result as "tři"
when the owner said "Sí". The narrow review-like vocabulary could not recover
that unknown word. This does not establish why Parakeet misrecognized it.

## Hypothesis and implementation

A bounded, single-word Unicode fragment can request clarification without
being recognized as an affirmative or requiring a per-language exception.
The retry repeats the validated pending proposal and asks for an explicit
addressed confirmation; no model inference or dispatch is performed on an
unknown fragment. Existing one-retry limit and original 20-second expiry
remain unchanged. Longer unrelated or contradictory utterances revoke.
Explicit cancellation has priority, including common short stop variants
during review only. The exact authorized confirmation grammar, core offer
revision and one-shot enforcement are unchanged. This mitigates recovery
failure, not ASR accuracy. A short unrelated word may trigger a reprompt;
it cannot authorize an operation. An expired proposal is still revoked.

## Diagnostic privacy contract

Owner requests review-debug data in subsequent JSON reports for this POC.
With both --dry-run and --review-debug, plus --report, persist a bounded
review_debug section with status, reason, raw review transcript, pending
proposal preview and decision. No recorded audio, no normal conversation
history, no credentials. Preview may contain action parameters and
transcripts may contain personal data: inspect before sharing. Reports
without --review-debug keep text and previews excluded. Debug is rejected
outside dry-run. Review records are capped at 256, with truncation indicated;
individual text fields have explicit length limits. Existing report metrics
remain compatible; report kind and filename prefix change to H4.5-R4.
No additional dependencies or models.

## Validation and acceptance

Offline tests reproduce the exact "tři" failure, handle other Unicode
single-word fragments without authorizing, preserve cancellation and
expiry behavior, reject contradictory phrases, verify one synthetic
dispatch solely after a valid repeat, and verify report opt-in,
boundedness and default privacy. Full suite: 434/434 passed.
Target dry-run pending. Acceptance requires the retry to retain and repeat
the original proposal, then accept one valid addressed confirmation without
repeating the original request. The debug JSON must identify the first
capture and subsequent decision. Native target resource cost unmeasured;
one additional prompt/capture is bounded by the existing review deadline.
EXP-002 formal status unchanged.
