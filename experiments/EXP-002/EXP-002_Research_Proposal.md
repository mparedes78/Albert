# EXP-002 — Node Capability Discovery (proposal)

**Status:** PROPOSED — research/design only, not approved for implementation or execution.  
**Prerequisite:** EXP-001 accepted with limitations; use its measured local baseline and preserve its limits.  
**Host:** MAXIOMEN, Windows 11 + Ubuntu WSL2. No second physical node required or simulated by default.

## Objective and hypothesis

Determine whether a logical research node can publish a reproducible, versioned, model- and kernel-neutral description of static resource capabilities and time-dependent operational state, using existing read-only mechanisms. Hypothesis: explicit support, availability, context, measurement provenance and unknown states are sufficient inputs for later remote inference and adaptive placement studies without inventing a scheduler or probing every model.

## Proposed architecture and research questions

Reuse -> Configure -> Integrate -> Extend -> Build. Start with Linux inventory and existing NVIDIA/WSL/Windows and llama.cpp discovery commands; investigate their official documentation and existing portable discovery interfaces before choosing adapters. Distinguish physical host, guest, logical node, compute device and execution backend. Distinguish static capabilities (CPU ISA/topology, hardware RAM/VRAM, backend support) from dynamic observations (available memory, disk, GPU availability, timestamp and freshness). Do not add host and guest resources together or presume vCPU count equals usable independent physical CPU capacity. Explicitly distinguish unknown, unavailable, unsupported and observed zero. Record unit, source, scope, observation time and evidence reference for each field; avoid unnecessary personal identifiers or serial numbers.

Propose a small versioned machine-readable capability contract for review, not a final API or schema. Local offline inventory only; no discovery broadcasts, remote agent, privileges escalation, cloud services, model downloads, new hardware or kernel/driver changes. No authentication/network coordination implementation at this stage.

## Proposed procedure and acceptance gates (owner review required)

| ID | Candidate test | Proposed gate |
|---|---|---|
| EXP002-T01 | Identity and topology mapping | Logical node/host/guest/device relationship identified; physical vs visible/virtual counts explicit; no duplicate resource accounting. |
| EXP002-T02 | Static inventory | CPU architecture, ISA, topology, RAM capacity, device/backend support recorded with scope and source; repeated snapshots agree for stable fields. |
| EXP002-T03 | Dynamic inventory | Availability, units, timestamp and freshness recorded; finite nonnegative values where applicable, unknown is not zero. |
| EXP002-T04 | Cross-source reconciliation | Host, WSL, NVIDIA and existing runtime observations reconciled where comparable; conflicts explicitly represented. |
| EXP002-T05 | Failure handling | Missing capability/provider, malformed result, unavailable device and stale timestamp produce explicit statuses, not fabricated values; use offline fixtures first. |
| EXP002-T06 | Reproducibility and budget | Versioned schema/fixture, bounded read-only collection and automated validation, provenance, latency and measured resource overhead. |
| EXP002-T07 | Privacy / portability review | No unnecessary device serials or personal data; backend/platform-specific fields isolated; future adapters remain optional. |

No test reported as executed. Establish exact tolerances, budgets and tools before approval. Reuse existing EXP-001 inventory and telemetry; avoid repeating inference benchmarks. Proposed initial envelope for owner review: no persistent listeners, no package/model downloads, <=60 seconds per inventory collection, <=1 MiB per standardized snapshot excluding separately budgeted raw logs. No Performance mode required for inventory; record actual power profile. Do not infer throughput from static capacities. Separate illustrative fixtures from observed hardware. Document failures and reversible workarounds.

## Deliverables and subsequent gate

Research review with primary documentation, proposed versioned capability schema and field semantics, test/acceptance plan, resource budget, evidence plan and updated roadmap/decision register. Build a minimal collector only after owner approves. EXP-003 remote inference is not part of this experiment. Prioritize a single-node inventory baseline before multi-node simulations.
