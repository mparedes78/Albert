# POC-001-H3.1-R1 — Media classifier contract mismatch

## Target observation

H3.1 owner report: 251/251 tests; five successful endpoint captures and transcriptions after microphone signal recovery. Resident transcription took 59–108 ms (capture time excluded). Greeting, music clarification, contextual Rock proposal, and typed cancellation worked. The ten-turn acceptance sequence is incomplete. A generic music turn and a direct Queen request returned invalid proposals.

The owner reran the classifier without actions. Generic music returned unrecognized with an empty query. Contextual Rock returned media.search with a literal query. The direct Queen request returned completed JSON with intent media.open-youtube and query Queen, violating the homepage operation contract.

## Objective, constraints and hypothesis

Clarify the two public-media intents in the classifier prompt and narrowly repair this exact mismatch when explicit media-request evidence and an independently validated literal query are present. Hypothesis: the observed label error can be recovered without a second LLM call or relaxed authorization.

## Implementation

Only a nonempty string query paired with media.open-youtube is eligible for remapping. Explicit media-request vocabulary is required. The candidate must pass existing proposal validation and deterministic user-evidence checks. A failed check yields missing proposal/clarification, never execution. Other malformed records remain invalid. The normal preview and typed confirmation are unchanged. No microphone, voice output, model, network or agent scope changes.

## Acceptance and evidence

Ten added offline regression cases cover the reported record, contextual search, rejected invented query, negation, private playlist, generic music, missing search evidence, valid homepage, unrelated invalid intent and wrong record shape. Full offline suite: 261/261. Target smoke is NOT RUN. Repeat the diagnostic cases, then the direct and contextual spoken requests. No action is allowed before confirmation.

This is a targeted semantic repair, not proof of general classifier reliability. The original invalid generic-music record was not observed and its root cause remains unverified. No measured new resource requirements, and no EXP-002 gate changed.
