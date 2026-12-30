# AlbertIQ — Research backlog intake, 2026-12-26

Status: Registered for review; no implementation, new experiment, hardware acquisition, architecture freeze or January execution approval.

Sources: two owner-supplied exploratory notes and full project archive `AlbertIQ (3).zip` (baseline v0.1.7-draft plus subsequent unreleased documentation/source). The originals are retained unchanged:
- [Conversation notes](research-intake/20261226/AlbertIQ_Conversation_Backlog_Review.md)
- [CoffeeGPT notes](research-intake/20261226/AlbertIQ_CoffeeGPT_Backlog_Review.md)

The second source remains Spanish as historical provenance; canonical research registrations are in English. Reading leads in the notes have not been independently verified in this intake; they are not established prior-art findings or evidence of novelty.

## 1. Vision and distinctions

Retain the existing primary objective: human-directed, natural intent-oriented computing with an AI-native, adaptive DCOS. The Computer experience is one module; the Cognitive Fabric is a candidate reference architecture enabling cooperation. Distributed execution and independent kernel development are means, not goals independent of measured utility. The broader "organization of intelligences" framing is a research hypothesis, not a new declared solved paradigm. Preserve the distinction between a human-owned objective, organization-owned work/evidence, temporary agent responsibilities, reasoning-provider capabilities and hardware execution environments. A device supplying storage or compute need not be an agent.

Four levels should remain distinguishable in reviews: research principles, proposed architecture, products/modules, replaceable implementations. A useful synthesis may be worthwhile without proving novelty or superiority. Compare language models, deterministic algorithms, symbolic/constraint solvers and specialist providers where the task warrants it; a common endpoint does not prove semantic equivalence. No new abstraction or universal plugin requirement: compare direct calls, interfaces, IPC and remote execution only at a justified boundary.

## 2. Deduplication and routing

| Intake topic | Existing coverage | Integration disposition |
|---|---|---|
| Independent autonomous models cooperating (Coffee IDEA-001, DCI-001–007) | RES-001.09/.10; EXP-002/003/006–011; Cognitive Fabric | Retain discovery, remote invocation, delegation, recovery and membership under the existing IDs. Register RES-001.14 for the distinct collective reasoning quality/coordination-cost comparison, including cross-review and role assignment. DCI IDs remain historical suggestions, not new experiment IDs. |
| Hardware Cooperative Computing (IDEA-002) | RES-001.03/.06/.07/.11; RES-003.03/.05/.06/.07/.11; EXP-002/009/010 | Extend existing scope with capability-aware decomposition across CPU/GPU/NPU/DSP/storage/network, fixed vs adaptive placement; no separate duplicative primary track. SSD is storage, not free VRAM or proven extra inference capacity. |
| Adaptive cognitive coordination and scalable topologies (IDEA-003) | RES-001.05/.07/.09/.10; RES-003.09; EXP-005/008–011 | Extend existing scope: direct, group/hierarchical, hybrid and adaptive coordination, deterministic vs model-assisted rules. Compare costs before choosing. 2/4/8/16 logical nodes are ideas, not committed scale; million-node simulation cannot validate real inference. |
| Designed/emergent/hybrid inter-agent communication; unfamiliar models and partners | RES-001.05/.09; RES-003.09 transport | Register RES-001.15 for semantic interoperability and meaning transfer, not another transport or protocol implementation. |
| Organization continuity despite replacement; retention of commitments, knowledge and dissent | RES-001.10; Cognitive Fabric semantic checkpoints and recovery | Register RES-001.16 as complementary higher-level transfer/validity comparison. Existing worker recovery and neural recovery remain distinct. |
| Applying roles and review to the project's own development ("albertear") | RES-001.10/.12 and existing research workflow | Use as candidate bounded corpus in RES-001.14, not a change to the production workflow or a second role framework. Model consensus alone is not evidence. |
| Personal adaptive cognitive scheduler | RES-002.03/.08/.11/.12 cover context/interaction; RES-001.07 covers computational scheduling | Register RES-002.13 as voluntarily consented human task-scheduling research, distinct from node scheduling. Selective time-of-day anecdotes are not a performance result. |
| Interaction-first Computer module, voice, short commands, progressive context, confirmation | RES-002.01–.12; closed POC-001 and its Computer handoff | Reference existing work; no duplicate speech research or POC reopening. |
| Federated learning / shared adaptation | Vision differentiates learning from inference and agents; RES-001.12 security; RES-001.10 semantic knowledge | Deferred intake candidate INTAKE-20261226-01. Distinguish model updates from procedural/context learning. Requires privacy, threat model, benefit and feasible baseline; no training experiment authorized. |
| Energy-aware placement, renewables, batteries, heat reuse | RES-001.07, RESOURCE_BUDGETS, RES-003.07/.11 | Energy cost already relevant to placement when credible measurements exist. Defer facility/energy-system studies as INTAKE-20261226-02; no system construction. |
| Long-horizon scientific collaboration | Vision/reference scenario; future EXP-011 | Representative harmless bounded tasks can test collaboration. Speculative application goals are not research commitments. Jokes and fictional scenarios are excluded from actionable backlog. |
| Hardware purchases, ARM/Metal/MLX comparison; repairing MSI | HARDWARE_BASELINE and RES-001.03/.11; RES-003.03/.04 | No acquisition or hardware service authorized. MAXIOMEN is the baseline. MSI is a potential second node only after owner-approved diagnosis and demonstrated stability; VRAM on multiple devices is not one address space. Defer new hardware until measured necessity. |

## 3. New pending research IDs

| ID | Question | Dependency / earliest gate |
|---|---|---|
| [RES-001.14](../research/RES-001/RES-001.14_Cooperative_Cognitive_Reasoning.md) | Do cooperative independent models or specialized roles improve task quality/cost compared with tuned single-model and independent ensemble baselines? | Local/remote request contract, resource bounds and basic task coordination; scoped synthetic corpus first; relevant EXP-011 design gate. |
| [RES-001.15](../research/RES-001/RES-001.15_Semantic_Communication_Interoperability.md) | Which designed/emergent/hybrid communication carries task meaning reliably to changing partners? | Basic communication and versioned capability boundaries; RES-001.05, RES-003.09. |
| [RES-001.16](../research/RES-001/RES-001.16_Organizational_Continuity.md) | What minimum durable information permits successor agents/models to continue and correct work under original authority? | Semantic task recovery RES-001.10, authorization .12, reliable task state and recovery evidence. |
| [RES-002.13](../research/RES-002/RES-002.13_Adaptive_Personal_Cognitive_Scheduling.md) | Can consented user-specific task scheduling improve quality and sustainable effort within normal working hours? | Deferred; user approval, privacy safeguards, reliable outcome measures; independent of system scheduler. |

All four are registered **PENDING RESEARCH**; they are not implementation priorities, validated hypotheses, claims of novelty or approved experiment IDs.

## 4. Baseline reconciliation

Source of truth: existing formal closure records over historical plan/status paragraphs.
- EXP-001 Accepted with Limitations (owner-approved; original mixed hybrid repeatability and attribution/provenance limitations preserved).
- EXP-002 formal INCONCLUSIVE; owner qualified acceptance for exploratory Cognitive Assistant reuse only. T03/T05 PASS; other gates INCONCLUSIVE. Further distributed scheduling/portability/independent-node claims require reopening relevant evidence gaps. Do not treat snapshot values as reservations.
- Actual POC-001 Local Intent and Voice Interaction CLOSED — DEMONSTRATED WITH LIMITATIONS. The earlier execution-plan table used POC-001 as a proposed *foundation* work package; actual owner-created experiment directory is the interaction slice. Do not renumber either historical record or automatically grant the earlier POC-002 dependency. The current foundational state is tracked by EXP IDs.
- POC-001 Computer handoff and opt-in runtime trim are present. Hardware query succeeded isolated; concurrent voice integration stopped at guest RSS guard. See PROB-006 and Computer handoff. Voice authorization and playback remain unaccepted.
- EXP-003 remains the canonical remote inference experiment in the roadmap. A historical implementation-status sentence also suggested cognitive memory retrieval for EXP-003; that does not redefine the existing experiment. Route memory retrieval to RES-002.03 and RES-001.10/.16 and create a new experiment ID only at its approved design gate.
- Root README in the supplied archive is a POC-001-F-R4 patch README, not a project overview. Leave unchanged to avoid overwriting unidentified packaging provenance; current status is given by this checkpoint and the canonical references. No source runtime, backups, installed virtual environments or evidence ledgers are replaced by this intake.
- Original closure records, gate values and private evidence remain unchanged. The project has not demonstrated multi-node distributed inference, collective reasoning superiority or production OS operation.

## 5. Research discipline

Keep idea capture separate from acceptance or scheduling. Formulate falsifiable hypotheses, identify existing tools and primary sources before designing, distinguish natural-language/conventional/deterministic baselines, predeclare workload and allowed resources, preserve negative/inconclusive/invalid results separately, and document whether to retain/iterate/narrow/defer/stop. Cost includes tokens, compute, communication, coordination, human effort, rework and experiment overhead. Only one active implementation/measurement POC at a time. New ideas can be reviewed without displacing authorized work; any paradigm-changing discovery requires closure/review of the current scope and explicit replanning with the owner.

The [January execution proposal](JANUARY_2027_EXECUTION_PROPOSAL.md) is a prioritization draft for owner review, not an approved calendar. No new ID for an experiment was assigned by this integration.
