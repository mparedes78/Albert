# CORE-002 — Minimal functional architecture (review draft)

Date: 2026-12-30. This proposal specializes the existing
[architecture principles](../ARCHITECTURE_PRINCIPLES.md) and
[cognitive fabric](../COGNITIVE_FABRIC.md). It establishes review criteria,
not approved APIs, deployment boundaries, a language choice or a new ADR.

## Scope

The first useful end-to-end slice is local, text-first system resource
observation with contextual refinement. It exercises the boundaries needed
by future cooperation without introducing a distributed scheduler, database,
message broker, custom kernel or speech service before they are required.

## Candidate responsibilities

| Responsibility | Minimum behavior |
|---|---|
| Requester | Express and refine a goal; grant or refuse authorization when required |
| Goal | Describe the desired outcome, constraints and owner; survive individual assignments conceptually |
| Task | Bounded work derived from a goal; carry task identity, scope, status and result |
| Actor | Autonomous participant identified by capability; requester and executor are roles, not fixed physical machines |
| Capability | Describe supported work, input and result constraints, resource needs and effect class |
| Interpretation | Convert conversational input to a proposed goal or clarification; provide no authority to execute |
| Coordination and authorization | Validate scope and capability, enforce deterministic policy, bind consent to the exact proposal and consume it at most once |
| Execution | Obtain an observation through a selected capability and return a verified outcome |
| Context and evidence | Retain relevant conversation, correlation and decision records without requiring a specific memory technology |

An actor may use zero, one or several model providers. A node hosts actors and
contributes resources; the concepts are distinct. A single process may host
the first roles. Keep logical identities explicit so future placement is a
separate decision; this does not imply fault tolerance on one machine.

## Request flow

~~~mermaid
flowchart TD
    R[Requester] --> I[Interpretation and context]
    I --> G[Goal and proposed task]
    G --> A[Capability selection]
    A --> P[Deterministic policy]
    P -->|Allowed within scope| E[Actor and capability]
    P -->|Missing approval or scope| I
    P -->|Denied| F[Explicit denied result]
    E --> O[Verified observation or error]
    O --> V[Response to requester]
    F --> V
    V --> T[Trace and decision evidence]
~~~

Policy checks must be enforced at the execution boundary for every effect.
Conversation cannot expand capability scope or bypass authorization. An
ambiguous or expired approval must never authorize a different proposal.
Model output is untrusted and can be rejected. A read-only capability may be
allowed by an explicit policy without requiring a confirmation for every
query; this policy is a design decision to review.

## Initial contracts to review

- Goal identity and acceptance conditions; task identity/correlation,
  executor selection, status, constraints and outcome.
- Capability descriptor and typed result containing source, metric, unit,
  timestamp, freshness and failure information.
- Interpretation provider input/output, validation, timeout and error semantics.
- Policy request and decision, including proposal revision, scope, authority
  and expiry where consent is necessary.
- Trace metadata and configurable private evidence retention.

Use POC-001's lifecycle and contracts as candidates. Assess actual provider
and platform coupling, licensing, testability, and the gap between their
legacy Intent and Core goal/task semantics before extracting or adapting
code. Prefer existing stable types and mechanisms where requirements match.

## Acceptance and unresolved decisions

The first slice has the acceptance goals in [the execution plan](EXECUTION_PLAN.md).
Before implementation, review whether the proposed role boundaries can be
expressed with minimal code in the existing language, which provider and
observation adapters should be reused, and how the qualified scope of EXP-002
affects the functional collector. Define concrete contract schemas and
predeclared tests under CORE-003 once these boundaries are agreed.

Physical multi-node cooperation, durable task recovery, neural inference
migration, speech authorization, broad application control, kernel
replacement and production security remain outside this slice. They will
need separate evidence and acceptance gates.
