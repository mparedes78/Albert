# Cognitive Fabric

## Membership and capacity

Each node (hardware plus runtime/OS) should be autonomous and may operate locally while disconnected. It advertises identity, supported models and tools, CPU/GPU/VRAM/RAM, network characteristics, availability and observed performance. Nodes can have temporary roles: planner, worker, validator, coordinator or specialist. Leadership should be replaceable; no physical host should be conceptually indispensable. A single-node configuration cannot provide physical redundancy and a partition can constrain safe coordination.

A scheduler should consider suitability and expected usefulness rather than raw GPU capacity alone: latency, quality, reliability, energy, specialization, load, transfer costs, deadlines and recovery cost. A node may propose assistance or reassignment; the coordination plane approves ownership changes and validates effects.

## Durable goals and responsibilities

A goal and its work state outlive transient workers. Proposed task envelope:

```yaml
task_id: task-0042
goal_id: research-001
status: running
assigned_node: node-b
assignment_epoch: 7
required_capabilities: [document_extraction, language_reasoning]
checkpoint_ref: checkpoint-008
progress: 0.65
priority: high
dependencies: [task-0041]
recovery_policy: reassign
execution_lease: 30s
result_validation: required
idempotency_key: research-001-task-0042
```

These fields and values are illustrative, not an approved wire format or timeout. Durable state should store the goal, accepted decisions and evidence, completed work, unresolved requirements, artifact references, permissions and ownership metadata. Semantic checkpoints preserve the context needed to resume, not necessarily the neural hidden state or KV cache. Every checkpoint must have a version and validation policy; choose retention/replication according to failure cost and data sensitivity.

## Recovery story

1. Nodes A, B, C and D collaborate on a goal. B has extraction responsibility.
2. B stops responding. The coordination layer observes heartbeat loss and determines whether its lease is expired; an unavailable node is not necessarily dead.
3. If safe, responsibility is reassigned with a new epoch/fencing token. C resumes from the latest usable checkpoint or redoes the necessary work; D may assist.
4. B reconnects and reports the old assignment, progress, model/schema version and partial results. Reconcile against authoritative goal and task state.
5. If still valid and useful, let B resume or assist under a current assignment; if others completed the task, discard obsolete work or validate and merge a nonconflicting contribution. B can then accept another responsibility.

Expected outcome: no lost goal, no duplicate committed effect, traceable state transitions, and recovery cost that is measurable. A disconnected worker must not be allowed to commit effects on an expired assignment. Exactly-once external effects cannot be assumed; use idempotency and explicit reconciliation where possible.

## Coordination and trust

Evaluate leases, heartbeats, monotonically increasing assignment epochs, fencing, retries, idempotency, replicated durable state, consensus where needed and result validation. Distinguish safety from availability in network partitions. For critical writes, a quorum or alternative authoritative mechanism may be needed; do not require global consensus for every inference token. Authenticate members; apply authorization to tools, shared memory and data export. Data and tool outputs are untrusted input, not commands. Use telemetry to make failures and ownership changes observable.

## Two meanings of recovery

- Cognitive recovery: resume an objective using durable semantic context and artifacts; some work may need regeneration.
- Neural recovery: rebuild or restore compatible model partitions, runtime state and cache/checkpoint data; recomputation may be unavoidable. Research granularity and costs rather than promise transparent continuation.

## Acceptance scenarios

| ID | Event | Desired observable outcome |
|---|---|---|
| DIST-001 | Join | Discover trusted node and capabilities |
| DIST-002 | Worker loss | Recover or reassign incomplete task |
| DIST-003 | Rejoin | Reconcile stale ownership and useful progress |
| DIST-004 | Duplicate result | Deduplicate committed effects |
| DIST-005 | Partition | Reject conflicting/stale writes |
| DIST-006 | Faster/new specialist | Replan only if beneficial |
| DIST-007 | Coordinator loss | Restore logical coordination if redundancy/quorum permits |
| DIST-008 | One node | Preserve supported local operations |
| DIST-009 | Model update | Validate/drain/rollback without kernel rebuild |
| DIST-010 | Priority change | Adapt assignments and respect dependencies |

All are proposed tests, not passing results. Simulated isolation does not demonstrate resilience against physical host failure.

## Conceptual recovery sequence

```mermaid
sequenceDiagram
 participant C as Coordination plane
 participant B as Node B
 participant R as Replacement node
 B->>C: Publish checkpoint and progress
 Note over B,C: B stops responding
 C->>C: Confirm lease expiration and issue new epoch
 C->>R: Assign remaining work with checkpoint reference
 R->>C: Publish validated progress or result
 B->>C: Rejoin with previous epoch and partial results
 C->>C: Reconcile task status and validate usefulness
 C->>B: Resume, assist, discard stale work, or accept new assignment
```

This sequence describes a logical coordination role; replicas or a replacement coordinator may host it, and a quorum may be required for authoritative changes.
