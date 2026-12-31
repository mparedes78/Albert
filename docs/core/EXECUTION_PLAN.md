# Albert Core — Execution plan v0.1

Date: 2026-12-30. Scope acknowledges the owner's agreement to proceed with
repository organization and architectural preparation. The work packages
below are the working sequence. Detailed architecture and implementation
decisions remain subject to review.

## Objective

Deliver incremental usable behavior without consuming the research track or
promoting experimental implementations wholesale. Follow Reuse → Configure →
Integrate → Extend → Build.

## Work packages

Current checkpoint: CORE-003 published on main (owner-reported e8f5dbc).
CORE-004 and CORE-005 feature integration was reported complete by
the owner; remote commit identities have not been independently verified.
CORE-006 is prepared on the CORE-005 content baseline under
[GitFlow](../BRANCHING_STRATEGY.md). The native memory adapters and
[target validation runner](SYSTEM_MEMORY.md) passed 15 new offline tests
(82 including regression). MAXIOMEN native Windows acceptance passed 5/5 checks with scripted
intent; the local evidence was reviewed. Live model target run: DEVIATION (3/4 semantic interpretations, 4/5
end-to-end checks); native scripted acceptance is unchanged.
[CORE-006-R1 clarification recovery](REFINEMENT_VALIDATION.md) is
prepared and offline-verified; live recovery passed 3/3 on the first clarification.

| ID | Work package | Exit outcome |
|---|---|---|
| CORE-000 | Consolidate baseline | Evidence and known limitations indexed; no historical rewrites |
| CORE-001 | Organize repository | Experimental runners relocated; shared documentation paths retained; scoped verification available |
| CORE-002 | Minimal functional architecture | Owner-reviewed responsibility boundaries, first vertical slice, trust model and explicit non-goals |
| CORE-003 | Fundamental contracts | Versioned logical interfaces and first two-actor interaction; offline contract verification |
| CORE-004 | Initial runtime | Single-host goal/task execution, capability selection, deterministic policy and observable results |
| CORE-005 | Conversational integration | Contextual refinement, typed intent and independent authorization through replaceable provider boundary |
| CORE-006 | First functional capability | Bounded, read-only system monitoring with fresh, attributable observations and honest failure responses |
| CORE-007 | Cooperative actors | Extend initial reassignment to richer cooperative delegation, dynamic responsibilities and multi-actor objectives |
| CORE-008 | Persistence and recovery | Durable objectives, interruption, reassignment and reconciliation evaluated against defined failure cases |
| CORE-009 | Voice integration | Replaceable STT/TTS and independently evaluated recognition, responsiveness, resource consumption and authorization |
| CORE-010 | First integrated version | Release candidate only after its declared acceptance criteria and dependency constraints are satisfied |

## First functional slice (CORE-002 through CORE-006)

A requester asks how much system memory or graphics memory is available,
refines the question if needed, and receives a factually grounded answer.
Start with one physical node, one read-only capability and replaceable
interpretation/rendering. Treat RAM and VRAM as distinct measurements.
Return only verified values and provenance, or an honest unavailable result.

Progress against this slice is bounded by its acceptance criteria:

- The requester can complete a direct and a contextual clarification case.
- A capability returns fresh resource observations with metric, unit, source,
  timestamp and outcome; no summing incompatible memory values.
- The deterministic boundary rejects unsupported and unauthorized effects.
- The returned answer matches the verified result, including metric and unit.
- A failed provider or collector has an explicit recoverable error outcome.
- Traces link input, proposal, authorization decision, execution and result.
  Raw personal input is kept private and retention is configurable.
- Automated tests cover the affected contracts and branches. A target run
  is only required where the acceptance claim depends on target behavior.

No numerical performance threshold is selected here. Baseline latency,
memory and provider behavior must establish meaningful thresholds before
performance acceptance. The existing 007-J and POC-001 outcomes are evidence
for candidate selection, not proof of the new Core runtime.

## Parallel research

Retain the existing research roadmap and experiment gates. In particular,
EXP-003 (remote inference), EXP-004 (partitioned inference), EXP-005
(communication overhead), and the later fault-tolerance and adaptive
placement experiments remain separate from the functional Core work.
RES-001.14/.15/.16 and RES-002.12 provide relevant research context. Their
research questions, formal results and scheduling decisions remain intact.

Core may propose research when a real requirement exposes a limitation.
The research team may offer qualified capabilities to Core. Neither
workstream implicitly passes the other's acceptance criteria.

## Working rules

- Approve the scope and acceptance criteria before architecture or runtime
  implementation. Record only consequential architectural decisions.
- Reuse previous evidence when the tested behavior and scope still apply.
  Run targeted regression for an instrumentation-only or isolated change.
- Preserve failed runs and deviations. Do not repeat a test merely to obtain
  a preferred status, or require manual interaction where a reliable
  automated fixture already proves the claim.
- Separate synthetic, logical single-host and independent physical-node
  results. Track latency, memory, error rates and evidence integrity where
  relevant.
- Keep raw evidence local, use explicit file staging, and review provenance
  before publication. Preserve unrelated work and avoid automatic push.
