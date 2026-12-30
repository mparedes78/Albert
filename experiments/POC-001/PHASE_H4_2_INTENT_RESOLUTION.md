# POC-001-H4.2 — Contextual intent resolution

## Objective and hypothesis
Separate bounded request state and parameter contracts from local language-model
classification. The hypothesis is that deterministic resolution of known missing
slots and explicit topic changes improves functional reliability without switching
the default 8B model or expanding the agent scope.

## H4.1 owner-reported baseline
Report ID: ab-20261223T000050868815Z.json. Each model completed 24 classifier
cases and 12 dialogue turns. 8B: strict raw 15/24, authorized 17/24, dialogue 6/12,
median classifier 308 ms. 14B: 20/24, 20/24, 10/12, 1398 ms. Both had zero
transport errors. Raw records showed redundant dollar/hardware query text and
a title-article mismatch. The old report remains unchanged.

## Requirements and design
- Version 1 registry declares the existing five supported intents and required
  query slot for media search. No new capabilities or dependencies.
- Preserve user-originated evidence and independent authorization. Every action
  remains subject to confirmation. No audio changes or background persistence.
- Retain a missing-media-query state across turns; resolve a short literal
  answer; reject ambiguous references and unrelated imperatives. Generic music
  with malformed classifier proposal may enter a known clarification state,
  but transport or incomplete-generation failures remain visible.
- Normalize only safe, literal, domain-specific redundant descriptors for
  parameterless hardware and exchange intents; require independent authorization.
- Explicit single-domain changes discard stale request state, not general
  history. A leading "No, mejor ..." on an explicit domain switch rejects the
  old request; subsequent negation still blocks authorization.
- A short explicit "Mejor [choice]" correction revokes the pending preview and
  requires a new confirmation. Cancel clears request state.
- Existing bounded chain/history, expiry, transport, model settings and
  authorization remain in place.

## Implementation and validation
Run python3 -B -m unittest -q. Existing and new offline regressions must all
pass. Run benchmark_dialogue_models.py --repetitions 2 on MAXIOMEN with both
local models installed and other Albert sessions closed. Existing 24 classifier
and 12 dialogue opportunities per model remain separate from 16 new contextual
turns. The original strict scoring remains; secondary equivalent-title scoring
accepts only the predeclared omitted-article alternative for the princesitas
case, not a general fuzzy match. No agents execute during the benchmark.

Target acceptance: all specified dialogue and context steps correct in repeated
runs; no invalid authorization, no transport failures, and report complete.
Track exact classifier and secondary equivalent scores separately. Any remaining
failures require review; no success inferred from offline tests.

## Resources and limitations
No new packages, model downloads, persistent memory or context-window increase.
Default model remains Qwen3 8B. Model latency is measured by the existing harness;
native RAM/VRAM and live microphone results are not measured by this patch.
Short free-text answers can still be misrecognized or ambiguous; full semantic
classification remains model-dependent. Exchange agent returns all three rates,
not a dedicated filtered quote agent. No YouTube playback confirmation. Typed
and addressed voice confirmation behavior is unchanged.

Offline validation: 335/335 tests passed. MAXIOMEN model and voice retests:
NOT RUN. Formal EXP-002 outcome unchanged.
