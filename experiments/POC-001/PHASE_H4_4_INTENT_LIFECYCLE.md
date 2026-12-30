# POC-001-H4.4 — Contextual Intent Lifecycle

## Objective and hypothesis
A locally managed, registry-driven request lifecycle should make multi-turn
intent completion and confirmation more predictable without larger models,
additional runtime dependencies or changes to the agent scope.

## Predecessor target evidence
H43R1_results.json, owner-provided target benchmark: both models completed
52/52 functionally equivalent opportunities (24 classification, 12 dialogue,
16 contextual), 42/42 locally contract-valid constrained calls per model,
zero transport errors. Classifier semantic v2 match: 8B 24/24, 14B 22/24.
Exact authorized classifiers 22/24 for both (the article in the public
search title is omitted). Classifier median 329 ms (8B) and 1620 ms (14B);
Ollama reported 100% GPU and 63% GPU respectively. This meets the H4.3-R1
bounded benchmark objective, not universal accuracy or EXP-002 acceptance.

## Requirements and design
Reuse the existing resolver, parameter parsers, model, wire schema, independent
evidence checks, agent dispatch and frontend authorization. Keep model output
untrusted. A draft is not executable. A locally validated complete resolution
may be staged as a single immutable offer containing the exact plan, revision,
user-evidence tuple and deadline. Confirmation consumes the offer once,
rechecking evidence, deadline and authorization before invoking an executor.
Cancellation, expiry, replacement and invalid corrections remove the offer.
An affirmative without an offer must never reach the model or executor.

The generic resolver accepts a literal replacement for the sole required
slot or an explicit registered "name: value" correction for multiple slots.
Use each slot's existing parser and validator; reject ambiguous or invalid
corrections. Established draft values cannot be silently overwritten by the
same-intent classifier. Existing model-based semantic inference still applies
for new requests. The default conversational path uses the generic lifecycle;
the query-only Plan/dispatch compatibility adapter is deliberately retained.
Multi-slot scheduling is a synthetic fixture, not a new supported agent.
Text corrections use the explicit "mejor ..." marker. Active voice
confirmation rules remain unchanged and do not yet route spoken corrections
as new requests. No speaker identification, persistent memory, or RES-002.12
implementation.

## Implementation and acceptance criteria
1. Add generic lifecycle and slot correction with immutable state/offer.
2. Connect current conversation to lifecycle without expanding agent permissions.
3. Test single/multiple/no slots, correction, refusal, expiry, policy/evidence
   change, duplicate confirmation, and transfer to a new same-domain request.
4. Re-run all predecessor tests unchanged. Run target smoke with Qwen3 8B:
   18/18 turn matches, every schema call locally valid, no transport errors,
   only expected synthetic dispatches, zero real agent executions.
5. Retest existing A/B benchmark if changing interpretation behavior.

## Evidence and resource constraints
Offline: 378/378 unit tests, including 17 new lifecycle/harness tests.
Target: NOT RUN. No added dependency, model, context budget or background
service. One small in-memory offer and draft; bounded history, request-size
and deadline policies retained. The new smoke uses the existing transport
and a synthetic executor; wall time is recorded per turn. Target latency,
RSS, voice capture and real agent effects remain unmeasured for this phase.
No change to formal EXP-002 or pending RES-002.12 research status.
