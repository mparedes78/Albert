# AlbertIQ Research — Vision-driven work plan
Version: 0.1.2-draft | Date: 2026-12-20 | Status: Proposed for owner review
No implementation or experiment execution is authorized by this document.

## Three research programs

RES-001 covers distributed cognitive computing; RES-002 covers intent-driven HCI; RES-003 covers AI-native OS architecture. The programs can progress conceptually in parallel; controlled POCs are prioritized by evidence and dependencies in [EXECUTION_PLAN.md](EXECUTION_PLAN.md). This newer plan governs execution order.

## 1. Primary objective
Transform human-computer interaction from application operation and command entry into natural, intent-driven communication with an AI-native, adaptive computing system. The functional inspiration is the Enterprise-D computer: the user expresses an objective, the system helps clarify it, plans and executes authorized work, and communicates useful results. Keyboard and mouse are optional interaction channels, not prerequisites. Voice-first is not voice-only; accessibility, privacy and task-specific visual interaction remain important.

Distributed AI is an enabling research direction, not the end in itself. The long-term DCOS vision is conditional on evidence that the underlying capabilities deliver useful improvements. A single-host implementation remains legitimate if distribution offers no benefit for a particular workload.

## 2. Reference capability scenario
A user says: “Computadora, analyze this repository and explain what changed.” The system identifies context and permissions, clarifies ambiguous intent, chooses appropriate model/tools, plans work, executes authorized read-only tasks, validates findings and communicates results. When supported by the topology, work can be distributed and recovered from interruption. The user can inspect evidence, correct the objective, cancel work or request a different presentation. Consequential actions require deterministic authorization. This is a target scenario, not existing functionality.

## 3. Traceability: purpose to research
| Capability | Means to investigate | Evidence or future validation |
|---|---|---|
| Natural intent and clarification | ASR/TTS, wake word, intent contracts, dialogue and context | Task completion without keyboard/mouse; clarification rate; latency; accessibility |
| Contextual, model-agnostic reasoning | Local inference, model lifecycle, provider contracts, context management | Correctness, controlled substitution, memory and latency |
| Authorized execution | Capability-scoped tools, deterministic policy, process/file abstractions | Allowed and denied actions, audit, cancellation |
| Adaptive computation | CPU/GPU placement, scheduling, tensor/layer/expert parallelism, communication | Workload-specific performance versus tuned local baseline |
| Continuity | Durable objectives, semantic checkpoints, neural recovery, membership | Rework, lost state, stale result rejection, recovery time |
| Dynamic presentation | Voice/text/visual output, situation-specific interface | Correct task completion and user control |

Interaction requirements are defined now as research direction. Implementation of voice, desktop, dynamic UI and user-facing OS features remains deferred until the experimental foundations have passed their relevant gates.

## 4. Staged work plan
| Stage | Work | Exit evidence |
|---|---|---|
| F0 | Consolidate AlbertIQ and historical MaxAI OS, approve scope and terminology | Owner-approved mission, bounded scenario, scope, risk and provenance records |
| F1 | RES-001 focused state-of-the-art review, starting with local inference and distributed AI | Primary-source evidence, comparison with existing systems, feasible experiment options and gaps |
| F2 | Design EXP-001, local inference baseline | Hypothesis, fixed model and workload, compatible engine, controls, acceptance criteria, resource ceiling, reproducibility plan |
| F3 | Execute EXP-001 after explicit approval | Raw logs, repeated trials, validated results, limitations and decision |
| F4 | EXP-002 through EXP-005 as justified: capabilities, remote execution, actual model partitioning, communication costs | Explicit topology, comparison with F3, no conflation of remote and partitioned inference |
| F5 | EXP-006 through EXP-010 as justified: failure, recovery, membership and adaptive placement | Correctness and measured cost; physical failure claims only with independent hosts |
| F6 | EXP-011: cognitive cooperation; durable intent, task ownership and reconciliation | Validated shared goal and recovery; deterministic authorization |
| F7 | Design minimal vertical AI-native interaction prototype | End-to-end user task, local-first where feasible, voice/text and authorization; separate owner-approved proposal |
| F8 | Evaluate deeper OS integration and optional kernel evolution | Demonstrated need, comparison with conventional foundation, credible driver and portability plan |

Stages are evidence gates, not calendar commitments. A failed experiment may lead to ITERATE, REDUCE, PAUSE, STOP or PIVOT; it does not force later work. Review one bounded study or experiment at a time. Retain existing roadmap IDs; historic MaxAI OS POC and RES identifiers are not active AlbertIQ IDs.

## 5. Working discipline
- Research existing software first; Reuse → Configure → Integrate → Extend → Build.
- Separate research questions, hypotheses, assumptions, reported claims, direct observations and decisions.
- Use primary papers, official docs, versioned source, licenses and reproducible procedures; register contrary evidence.
- Compare tuned existing systems and the no-build alternative; don't treat integration as proof of novelty.
- Define validity, resource limits and stop conditions before execution. Performance targets for later experiments must derive from the local baseline before their own execution.
- Document tests and metrics alongside each proposed feature/experiment. Preserve failures and raw evidence.
- Do not purchase hardware, install tools, implement the runtime, or freeze interfaces without owner authorization.
- Start with existing MAXIOMEN; independent physical-node and native-Linux evidence are separate from WSL2 logical-node evidence.
- Technical documents and identifiers in English; discussions in Spanish (current project instruction supersedes historical all-English conversation preference).

## 6. Immediate work session
1. Approve this vision-driven plan, including the distinction between objective and enabling research.
2. Review RES-001.01–04 first. Collect evidence sufficient for EXP-001, without attempting to solve all distributed AI topics.
3. Review hardware and runtime prerequisites on paper, then request approval for read-only inventory if needed.
4. Compare feasible local engines; select a candidate and control only after investigation.
5. Propose EXP-001 for explicit approval. No implementation in the current phase.

## 7. Open decisions
- Should the first eventual vertical use case be repository analysis or another bounded task?
- Which local engine, model and workload provide an informative, feasible baseline?
- When is physical distribution necessary versus a single-node runtime?
- What user-facing latency, privacy and task completion metrics are meaningful for the eventual interaction layer?
- What future evidence would justify privileged OS integration instead of a Linux user-space runtime?

## Cross-cutting platform requirement

Apply D-015 (docs/DECISIONS.md) and the kernel independence requirements in docs/ARCHITECTURE_PRINCIPLES.md. Linux/WSL2 is the initial research platform; kernel replaceability and continued hardware access are design objectives from the outset. Record platform coupling and migration risks before adopting dependencies. RES-003.03/.04/.12 owns driver and kernel portability feasibility; no kernel implementation is authorized by this requirement.

## F3 diagnostic checkpoint — 2026-12-20

EXP-001 diagnostics have started on MAXIOMEN; see [diagnostic status](../experiments/EXP-001/EXP-001_Diagnostic_Addendum_PROB-001.md). F3 exit gate remains unmet. User-directed operational discipline: provide complete self-contained commands at each step, state preconditions before runs, preserve failures, and automate repetitive measurements. This checkpoint does not authorize unspecified implementation or experiments.

## COMM-001 checkpoint — 0.1.5-draft

PROB-001 controlled CPU-only diagnostic reproduction met the candidate WA-001 mitigation gate on MAXIOMEN at eight and sixteen threads. This is not formal EXP-001 acceptance or a selected thread profile. Root cause, sustained workload performance, actual heterogeneous placement and formal resource measurements remain unresolved. See the PROB-001/WA-001 records, EXP-001 diagnostic addendum and community report. No new architecture decision or hardware expenditure.

## 0.1.6 checkpoint — 2026-12-21

45/45 synthetic samples, nine measured service blocks and 63/63 valid service requests collected; actual CPU/GPU/hybrid placement checks passed. Hybrid pp512 CV 10.69% exceeds the independent pp/tg threshold; shared-memory attribution remains OPEN. Operator verified 18 directory ledgers. See EXP-001_Results_20261221.md for the complete gate overlay, resource measurements, failures, and evidence limitations. No formal acceptance, final stack, universal tuning rule or cross-node inference claim. Earlier status text is historical and superseded by this checkpoint for current progress.

## Release-readiness governance — IP & Open Source Compliance
Owner agreed to add a cross-cutting workstream (2026-12-21), not to choose a product license or business model. Maintain third-party license/dependency register and ownership provenance, review contributor governance and generate a validated SBOM before distribution; obtain qualified legal review where necessary. See docs/compliance/ and roadmap. Keep personal research independent of employer/client code, devices and confidential information.

## 0.1.7 checkpoint — 2026-12-21

Owner-approved EXP-001 **Accepted with Limitations**. See [qualified closure](../experiments/EXP-001/EXP-001_Closure_20261221.md) for gates and preserved negative results. The original hybrid mixed pp512 remains INCONCLUSIVE; compliant isolated replacement CV 6.198% passes targeted repeatability only. T07 fixed contract replay 63/63 PASS; T01 provenance and T06 attribution limitations remain. Earlier status overlays are historical. EXP-002 [capability discovery proposal](../experiments/EXP-002/EXP-002_Research_Proposal.md) is awaiting design/execution approval; no new stack or scheduler selected.

## 2026-12-26 integration checkpoint

EXP-001 F3 qualified closure, EXP-002 F4 formal INCONCLUSIVE with scoped exploratory reuse and POC-001 closed interaction evidence are recorded in the [current intake](BACKLOG_INTAKE_20261226.md) and [Computer handoff](ALBERT_COMPUTER_MODULE_RESEARCH_HANDOFF.md). Do not equate administrative closure with unqualified gate acceptance or consider F4/F5/F6 completed. Keep the human-directed intent-first objective and distributed foundations priority. [January proposal](JANUARY_2027_EXECUTION_PROPOSAL.md): owner review before narrowing EXP-003 design. New questions stay in pending research until selected; no change to stage gates.

## 2026-12-30 — Core workstream

The owner agreed to maintain Research and Albert Core as distinct workstreams in the same repository. See the [Core baseline](core/BASELINE.md) and [execution plan](core/EXECUTION_PLAN.md). The 007-J integration candidate and POC-001 components retain their experimental provenance and limitations. Existing research stages, priorities and gates are unchanged. Core architecture is [under review](core/ARCHITECTURE_PROPOSAL.md); runtime implementation requires the appropriate design approval.
