# CORE-002/003 — Actor Interaction v1 (contract design review)

- Date: 2026-12-30
- Reported remote baseline: main, 8a5c7b1.
- Status: actor-first direction and bounded monitoring slice agreed;
  first actor interaction is the primary objective. Python is agreed as a
  provisional reference implementation, not the production language.
- Source evidence: [CORE-000](BASELINE.md), [CORE-002](ARCHITECTURE_PROPOSAL.md),
  [CORE execution plan](EXECUTION_PLAN.md).

## Architectural decisions for the first slice

The owner agreed that a cooperating actor is the fundamental participant.
An actor can request or execute work; these are per-interaction roles. A
model is an optional resource, and a physical node hosts actors and
provides resources. A service or hardware device need not be represented as
an actor unless it participates through an actor that accepts responsibility
for work.

An objective belongs to the collective and persists independently of
individual actors or executor assignments. Retain the requester identity as
provenance and authority context. Selected work may later be delegated or
reassigned without changing the objective. This first single-node, in-memory slice
demonstrates the logical boundaries only. Durability, fault recovery and
distributed actor discovery remain separate capabilities.

The primary objective of this increment is the first functional version of
interaction between cooperating actors. System monitoring supplies a narrow,
observable workload for that interaction. The requester can refine the
goal across conversational turns. Only one typed, read-only observation
capability is initially within scope.

## Actor Interaction v1

Two independently identified logical actors can exchange a bounded proposal
and its outcome in a single process. The requester proposes a task to an
executor with a declared capability. The executor evaluates its own
capability and availability, then explicitly accepts, declines with a reason,
or requests indispensable clarification. Acceptance is a commitment by the
executor, not a permission grant. The deterministic boundary independently
checks authorization for the exact accepted task revision before execution.
The executor returns a structured result or failure to the requester,
correlated with the original goal and task. An unsupported or declined task
remains unexecuted. A changed scope requires a new proposal or revision.

The minimum interaction is proposal, disposition, authorized execution,
and result. This is the first bounded version of the actor relationship,
without prescribing the eventual inter-actor transport, semantic language,
distributed membership, or negotiation mechanism. Actors can have different
implementations; neither must use an LLM.

## Proposed versioned contract boundary

Start with logical version 1 and an in-process implementation. Use simple
language-neutral names and values. Python standard-library types are a
candidate implementation because the existing experiments and offline
tests use Python; this does not select a permanent runtime or transport.

| Contract | Minimum information for the slice |
|---|---|
| Actor descriptor | Stable actor ID and advertised capability IDs. Roles follow each interaction. |
| Goal | Stable goal ID, originator identity, desired observable outcome and current scope; no permanent actor ownership. |
| Task | Task ID, goal ID, proposal revision, selected capability, typed parameters and proposed/accepting actor identity. The executor communicates an explicit acceptance, decline or necessary clarification with a reason. |
| Capability | Stable ID and version, accepted parameter schema, result schema and effect class. |
| Policy decision | Allow/deny, reason, requesting identity, and binding to the exact task and revision. |
| Result | Task and goal correlation, outcome status, structured observation or explicit error. |
| Trace | Correlation IDs, stage, decision/outcome, timestamp and evidence reference when relevant. |

No transport-specific envelope, generic workflow language, event bus, custom
schema engine, network protocol or persistence technology is needed to
validate the in-process contract. Add these only when a requirement exposes
a gap. Actor registration and selection must remain replaceable.

### Identity and lifecycle

The requester's actor identity initially comes from the trusted local
session configuration. The first slice does not authenticate an arbitrary
remote principal, infer identity from conversational text or allow
self-declared privileges.

A proposed task can move to ready only after the executor accepts the
resolved parameters and a deterministic policy permits that exact task
revision. Decline and clarification are distinct dispositions; neither
causes execution.
The following lifecycle is the design direction (cancellation and concurrent
execution are not implemented in CORE-003):

```text
PROPOSED -> ACCEPTED -> READY -> RUNNING -> SUCCEEDED
         |           |        |          -> FAILED
         |           |        -> CANCELLED
         |           -> DENIED
         -> DECLINED
         -> NEEDS_CLARIFICATION
         -> CANCELLED
```

Clarification belongs to the working goal/proposal context. No incomplete
proposal is executed. A correction revokes previous acceptance, readiness or approval
and yields a new revision if the proposal changes. Do not mutate a running
task implicitly from a conversational correction. A completed result remains
an observation of its recorded time, not a live reservation or perpetual fact.

### First capability

Candidate ID: `system.memory.observe`, version 1.

Input selects a known subject and metric (no paths, shell expressions or
arbitrary executable arguments). Use a local host subject for system memory
and a particular resolved GPU subject for dedicated graphics memory.
A shorthand such as "the graphics card" is resolved to the only compatible
GPU if there is exactly one known candidate; otherwise ask.

Reuse the metric vocabulary already employed by the exploratory collector
where semantics match:

- `memory.visible_total_bytes` and `memory.available_bytes` for system RAM in a specified observation scope. Installed capacity is a different metric.
- `accelerator.dedicated_memory_total_bytes` and
  `accelerator.dedicated_memory_free_bytes` for dedicated VRAM.

A successful observation carries subject identity, metric, integer value in
bytes, unit, source, observation timestamp and the applicable freshness
boundary (valid-until or explicit evaluation rule). The provider supplies or
the consumer establishes the freshness bound from an approved source-specific
policy; never manufacture freshness from a missing timestamp.

Display-unit conversion is deterministic. Use bytes at the boundary and
calculate displayed GiB from 2^30. The language model may help interpret or
render a response, but it cannot alter the metric, subject, value or unit.
Unknown, ambiguous, stale or failed reads are explicit outcomes, not zero
or invented numbers.

### Authorization

For the first local test scope, propose an explicit allowlist for the
configured local requester to invoke this bounded read-only capability.
A claim of capability or a model-generated proposal grants no permission.
Validate the requested subject, metric, capability and revision at the
execution boundary. Unknown identities, capabilities, parameters and
mutating effects fail closed. The policy does not require an additional
confirmation for every allowed memory read; other consent types are outside
this contract's initial implementation.

This narrow allowlist is implemented for the synthetic reference slice. Do not adopt a generalized
authorization framework, permission database or attestation mechanism at
this stage. A future policy must bind any required consent to the exact
proposal and prevent replay. The existing 007-J window-control evidence
supports the principle, not production authorization.

## Reuse and integration decisions

| Existing asset | Disposition |
|---|---|
| 007-J `snapshot()` | Reuse proven Windows memory API and NVIDIA CLI query techniques. They are platform adapters. Split by requested metric because the current routine couples RAM, disk and GPU failures. Preserve the original runner. |
| POC-001 `fresh_value()`, `summarize()` | Preserve the known/unknown/freshness checks and host/device distinctions. Their current presentation-oriented result is not the new typed observation. |
| POC-001 `IntentResolver` | Reuse the strict parameter-resolution approach. Existing types depend on POC-specific intents and providers; do not import the entire POC into the runtime. |
| POC-001 `IntentLifecycle` | Reuse revision, expiry and one-shot consumption behavior when consent is in scope. Do not add an unused approval workflow to the read-only slice. |
| EXP-002 collector | Formal disposition remains INCONCLUSIVE and approved reuse was scoped to exploratory POC work. Do not claim a production capability or import the entire capture pipeline. Reuse verified observation vocabulary and semantics. |
| llama.cpp/007-J dialogue | Candidate for the later conversational provider adapter. CORE-003 can verify typed contract behavior with fixtures without starting a model. |

Where a small existing code section meets the contract directly, extract or
adapt with provenance comments and focused tests. Avoid a duplicate
collector framework. Target-specific platform support is recorded explicitly;
the Core contracts do not require Windows or llama.cpp.

## First acceptance cases (predeclared)

| ID | Expected result |
|---|---|
| CORE-003-T01 | A human requester and deterministic executor have distinct stable actor identities; no LLM is required to represent either. |
| CORE-003-T02 | A complete memory request resolves to an exact capability, subject and metric; goal/task correlation survives contextual refinement. |
| CORE-003-T03 | Invalid/unknown capability, subject, metric or requester, or non-read effect, receives a deterministic decline or denial before any adapter is invoked. |
| CORE-003-T04 | An authorized result carries a non-negative integer byte value with the expected metric, subject, provenance and time. Distinct RAM/VRAM metrics cannot be accidentally substituted. |
| CORE-003-T05 | Missing, stale or malformed readings return explicit unavailable/failed outcomes; no fabricated observation and no duplicate shared-memory aggregation. |
| CORE-003-T06 | A revision change invalidates an existing policy decision; any later effect requires a decision for the new revision. |
| CORE-003-T07 | Fixture-driven contract tests run without a live LLM, physical GPU, microphone or real application side effects. |
| CORE-003-T08 | Trace identifies the proposal, executor disposition, policy result and outcome; private input is not automatically committed or published. |
| CORE-003-T09 | An executor can accept, decline or request clarification independently of the requester; only an accepted and authorized revision may execute. Decline and clarification produce no effects. |

Contract tests use synthetic data. Real platform behavior is a separate,
targeted CORE-006 gate. No target experiment rerun is required to validate
these contracts. Prior results remain admissible within their original scope.

## Reference implementation and evidence (CORE-003)

The standard-library implementation in `src/albert/` defines immutable
contracts, a trusted synchronous interaction boundary, and a read-only
memory actor with an injected measurement provider. The provider is
called only after an accepted proposal receives a correlated allow
decision. Availability is checked again before the call. Actor replies,
authorization decisions and results must bind to the exact proposal.
A duplicate or older revision is rejected within the current process.

The goal of this increment is to verify cooperation and authorization,
not to benchmark memory monitoring or choose a runtime language.
The interaction result schema is deliberately bounded to observations;
no generic serialization, transport, or arbitrary effect execution is
introduced. No LLM, platform-specific adapter, third-party dependency,
or hardware access is required.

Reproduce the synthetic verification from the repository root:

```text
python -B -m unittest discover -s tests -p test_actor_interaction.py -v
```

Development-copy result: **27/27 PASS** using simulated observations.
The acceptance cases T01–T09 are exercised by the contract suite.
The exact observation, reason, correlation and ordered trace are returned
to the requester. There is no automatic publication of private input.
These tests demonstrate logical boundaries, not independent process or
physical-node behavior.

Resource consumption: no inference, GPU workload or additional hardware
used. Latency and memory budgets are not validated by the unit suite.
The fixture execution time is not a production performance baseline.

Limitations: synchronous trusted in-process identities, volatile revision
history, no remote authentication, durable evidence store, concurrent
execution, cancellation, or authorization for mutating effects. The
reference cannot sandbox arbitrary Python actor implementations.
Real Windows/Linux observations and conversational adapters remain gates
for later increments. Prior experiment results are unchanged.

## Decisions still pending

- Wire serialization and external actor transport only when required.
- Define resource freshness and performance budgets from source timing and
  existing guard constraints.
- Select native components or another language only when measured
  requirements justify replacing Python. A different runtime may
  participate through the same logical contract; interoperability has
  not yet been demonstrated.
