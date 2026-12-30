# POC-001-H3.1-R2 — Non-action null query

## Evidence and objective

The owner confirmed H3.1-R1 successfully proposed and launched the public Queen search after explicit confirmation, while the generic music request still failed intermittently. Five diagnostic calls produced two empty-string queries and three JSON null queries, all with intent unrecognized. The latter were rejected. The defect is the non-action record normalization, not an ASR or media agent failure.

## Implementation and constraints

Treat JSON null and the empty string as absence of query exclusively for an exact two-field record with intent unrecognized. Both return no proposal, allowing the existing clarification path. Action queries remain strictly typed, unsupported intents and extra fields remain invalid, and explicit confirmation remains mandatory. No new dependency, network access, model configuration, microphone, memory or agent change.

## Acceptance and result

Six additional offline tests cover both absent query variants, contextual clarification, null action queries, unsupported intents, nonempty unrecognized queries and extra fields. Full suite: 267/267. Repeat the five-call classifier diagnostic and the spoken clarification sequence on MAXIOMEN. Target test: NOT RUN. No new resource requirement is expected; actual target latency remains unmeasured. No formal EXP-002 gate changes.
