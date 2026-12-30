# Research roadmap

The [vision-driven work plan](WORK_PLAN.md) defines gates preceding and following these experiments. RES-001 and explicit EXP-001 design approval precede execution. Existing IDs are retained. See [EXECUTION_PLAN.md](EXECUTION_PLAN.md) for POC mapping, test inventory, and prioritized research across RES-001/002/003.

Order is a proposal; select the smallest experiment that answers a real question. Research is initially low-level, then cognitive cooperation, then user experience. No experiment has been implemented or passed as part of this baseline.

| ID | Experiment | Evidence / acceptance intent |
|---|---|---|
| EXP-001 | Local inference baseline | Fixed model, prompts, configuration, resource and timing measurements |
| EXP-002 | Capability discovery | Reproducible CPU/GPU/RAM/VRAM inventory per logical node |
| EXP-003 | Remote inference | Identical request contract for local/remote execution; measure overhead |
| EXP-004 | Partitioned model | Demonstrate actual split computation, not independent prompts; record topology |
| EXP-005 | Communication cost | Compare latency and throughput against local baseline at controlled network conditions |
| EXP-006 | Worker failure | Interrupt execution and record failure behavior, state loss and detection latency |
| EXP-007 | Recovery | Restore compatible state or quantify necessary recomputation; avoid invalid results |
| EXP-008 | Dynamic join | Admit node, discover capabilities and observe new work placement |
| EXP-009 | Adaptive placement | Compare policy with static placement under changing resources |
| EXP-010 | Strategy comparison | Report tradeoffs across options, resource budgets and failure scenarios |
| EXP-011 | Cooperative models | Split shared goal, checkpoint semantic progress, reconcile stale/duplicate work |

EXP-004 through EXP-010 may need a second physical node for meaningful network and multi-GPU conclusions. Use host simulation first when it can answer the question; label simulated evidence explicitly.

## Low-level research tracks

- Tensor parallelism: split tensor operations, quantify communication and synchronization.
- Pipeline parallelism: split layers/stages, measure scheduling and transfer overhead.
- Expert parallelism: investigate MoE routing and expert placement where applicable.
- Distributed KV cache: examine lifecycle, compatibility, transfer and rebuild cost.
- Dynamic model placement and adaptive scheduling: placement under memory, latency and resource constraints.
- Heterogeneous computing: compare CPU/GPU and later devices; do not assume all backends support the same operations.
- Fault-tolerant inference: quantify retries, restarts, selective recomputation and checkpoint recovery.

## Pending intent-driven HCI research — registered 2026-12-23

| ID | Research | Status / acceptance intent |
|---|---|---|
| [RES-002.12](../research/RES-002/RES-002.12_Human-Albert_Interaction_Protocol.md) | Human–Albert Interaction Protocol | Pending research; investigate a model-independent, contextual intent protocol across voice, CLI and GUI, compared with unstructured LLM dialogue for reliability, predictability, efficiency and user control. |

Related to RES-002.01–.05 and .07–.11; separate from RES-003.09
(interprocess/inter-node communication). This is a research registration only:
no implementation, protocol freeze, experiment execution, hardware purchase or
reprioritization is authorized. Existing foundational gates remain in effect.

## Future vertical OS use cases (not first-phase deliverables)

| Feature | User outcome |
|---|---|
| FEAT-001 | Activate assistant by saying “Computadora” |
| FEAT-002 | Converse locally without mandatory cloud services |
| FEAT-003 | Change model without kernel rebuild; validate supported hot switching |
| FEAT-004 | Query processes, CPU/GPU/RAM and system status by voice |
| FEAT-005 | Perform authorized OS actions |
| FEAT-006 | Collaboratively refine an intent or prompt |
| FEAT-007 | Retrieve permitted files by meaning |
| FEAT-008 | Generate useful task-specific visual interfaces |
| FEAT-009 | Route to an appropriate model based on measured capability |
| FEAT-010 | Detect and report problems proactively |

## Long-term evolution

Research → Linux foundation → cognitive runtime → native experience → hardware optimization → evidence-gated kernel migration → possible microkernel implementation. Results may change this sequence. The initial experimental plan explicitly supersedes the earlier voice-first POC as the first priority, without discarding it from the long-term vision.

## Demonstration target

In a future multi-node demo, a user requests repository analysis; nodes split the work, one disconnects, others recover responsibility, the returning node reconciles its state, and a model is substituted without rebuilding the kernel. First prove each capability independently before integrating the demo. This is illustrative, not a commitment to a schedule or a guarantee of seamless inference migration.

## Cross-cutting platform requirement

Apply D-015 (docs/DECISIONS.md) and the kernel independence requirements in docs/ARCHITECTURE_PRINCIPLES.md. Linux/WSL2 is the initial research platform; kernel replaceability and continued hardware access are design objectives from the outset. Record platform coupling and migration risks before adopting dependencies. RES-003.03/.04/.12 owns driver and kernel portability feasibility; no kernel implementation is authorized by this requirement.

## EXP-001 progress overlay — 2026-12-20

[PROB-001/WA-001](PROBLEMS_AND_WORKAROUNDS.md) documents CPU thread scaling and its scoped mitigation; CUDA smoke performed. Full EXP-001 remains pending per [diagnostic addendum](../experiments/EXP-001/EXP-001_Diagnostic_Addendum_PROB-001.md). EXP-009 may later consider empirically selected thread counts and runtime waiting policies as workload-aware capability inputs; no scheduler implementation or priority change is approved.

## COMM-001 checkpoint — 0.1.5-draft

PROB-001 controlled CPU-only diagnostic reproduction met the candidate WA-001 mitigation gate on MAXIOMEN at eight and sixteen threads. This is not formal EXP-001 acceptance or a selected thread profile. Root cause, sustained workload performance, actual heterogeneous placement and formal resource measurements remain unresolved. See the PROB-001/WA-001 records, EXP-001 diagnostic addendum and community report. No new architecture decision or hardware expenditure.

## 0.1.6 checkpoint — 2026-12-21

45/45 synthetic samples, nine measured service blocks and 63/63 valid service requests collected; actual CPU/GPU/hybrid placement checks passed. Hybrid pp512 CV 10.69% exceeds the independent pp/tg threshold; shared-memory attribution remains OPEN. Operator verified 18 directory ledgers. See EXP-001_Results_20261221.md for the complete gate overlay, resource measurements, failures, and evidence limitations. No formal acceptance, final stack, universal tuning rule or cross-node inference claim. Earlier status text is historical and superseded by this checkpoint for current progress.

## Cross-cutting workstream: IP & Open Source Compliance
Owner agreed on 2026-12-21. Track provenance and license/notice obligations before release, maintain ownership and contributor records, complete dependency and model inventory, generate validated SBOM and review applicable distribution terms. See docs/compliance/. No license choice, legal opinion, commercialization/acquisition claim or new implementation milestone. This is a release-readiness gate, not a diversion from distributed inference research.

## 0.1.7 checkpoint — 2026-12-21

Owner-approved EXP-001 **Accepted with Limitations**. See [qualified closure](../experiments/EXP-001/EXP-001_Closure_20261221.md) for gates and preserved negative results. The original hybrid mixed pp512 remains INCONCLUSIVE; compliant isolated replacement CV 6.198% passes targeted repeatability only. T07 fixed contract replay 63/63 PASS; T01 provenance and T06 attribution limitations remain. Earlier status overlays are historical. EXP-002 [capability discovery proposal](../experiments/EXP-002/EXP-002_Research_Proposal.md) is awaiting design/execution approval; no new stack or scheduler selected.

## Integrated research intake and current status — 2026-12-26 (unreleased)

The owner-supplied [intake](BACKLOG_INTAKE_20261226.md) consolidates two exploratory conversations without duplicating existing hardware, coordination or interaction tracks. Registered pending research only:

| ID | Focus | Relation |
|---|---|---|
| [RES-001.14](../research/RES-001/RES-001.14_Cooperative_Cognitive_Reasoning.md) | Cooperative cognitive reasoning and roles | Quality/cost of independent-model cooperation; RES-001.09/.10, EXP-011 |
| [RES-001.15](../research/RES-001/RES-001.15_Semantic_Communication_Interoperability.md) | Semantic communication and interoperability | Meaning/partner change, distinct from transport RES-003.09 |
| [RES-001.16](../research/RES-001/RES-001.16_Organizational_Continuity.md) | Organizational continuity and evidence transfer | Complement to RES-001.10, not neural recovery |
| [RES-002.13](../research/RES-002/RES-002.13_Adaptive_Personal_Cognitive_Scheduling.md) | Adaptive personal cognitive scheduling | Deferred human task planning; not node scheduler |

Extend existing RES-001.03/.05/.06/.07/.09/.10/.11, RES-003.03/.07/.09/.10/.11 with hardware cooperation, scalable/hybrid topology and scoped resource questions as mapped in the intake. Deferred intake candidates do not authorize training or energy projects.

Current checkpoint supersedes historical progress sentences above: EXP-001 [Accepted with Limitations](../experiments/EXP-001/EXP-001_Closure_20261221.md); EXP-002 [formal INCONCLUSIVE, owner qualified exploratory reuse only](../experiments/EXP-002/integration/EXP002_FINAL_QUALIFIED_RESULT.md); POC-001 [CLOSED — DEMONSTRATED WITH LIMITATIONS](../experiments/POC-001/POC-001_CLOSURE.md), [Computer handoff](ALBERT_COMPUTER_MODULE_RESEARCH_HANDOFF.md); EXP-003 remote inference not started. PROB-006 is open. No new formal gate or approval. See [January execution proposal](JANUARY_2027_EXECUTION_PROPOSAL.md) for proposed priorities and owner review; existing IDs, architecture and experiment ordering remain intact until explicit approval.
