# AlbertIQ — Research, POC and validation plan
Version: 0.1.2-draft | Date: 2026-12-20 | Status: Proposed for owner approval

## Purpose and constraints
The three research programs jointly serve a new natural human-computer interaction paradigm, adaptive distributed intelligence and an AI-native hardware-aware operating system. Linux/WSL2 is the preferred experimental foundation, not a commitment to a final kernel. No implementation, installation, purchase or experiment execution is authorized by this plan. Existing MAXIOMEN resources only; distinguish logical from physical distribution. Technical documentation in English, discussions in Spanish.

## Priority and dependency plan
| Work package | Research output | Priority / dependency |
|---|---|---|
| RES-001.01 + .03 (narrow initial scope) | Local engine/tooling comparison and hardware/WSL feasibility | First; needed for EXP-001 |
| RES-002 initial requirements | One reference intent-driven user task, user controls, measurable interaction outcomes | Small conceptual study in parallel; no UI work |
| RES-003 initial feasibility | Linux baseline vs possible native foundation; NVIDIA driver/backend constraints and alternatives | Small conceptual study in parallel; no kernel work |
| EXP-001 design and approval | Fixed workload/model/runtime, instrumentation, correctness, budget and repetitions | After first RES-001 evidence |
| RES-001.02/.04–.09 | Partitioning, remote vs local, transfer, failure and scheduling | Just in time for each next POC |
| RES-001.10–.12, RES-002 and RES-003 | Durable cognitive coordination, deeper interaction and OS feasibility | Progressive, based on experiment needs |
| [RES-002.12](../research/RES-002/RES-002.12_Human-Albert_Interaction_Protocol.md) | Human–Albert interaction protocol study: normalized intent, progressive context, mutual adaptation and measurable outcomes | Pending; no priority change or implementation approval; coordinate with RES-002 and relevant POC evidence, separate from RES-003.09 |

Do not attempt to close all tracks before starting EXP-001. Research may proceed in parallel conceptually; execution is sequential by default to conserve time, shared hardware and assistant usage. Only one active build/measurement POC at a time. Security and reproducibility are cross-cutting.

## POC roadmap (proposed IDs; existing EXP IDs retained)
A POC is a bounded integrated capability; an EXP is a narrow controlled experiment; a test is a verification case within an experiment or POC. POCs never imply completion of every listed experiment if a justified gate reorders, narrows or removes work.

| POC | Capability and experiment mapping | Initial verification conditions | Dependency |
|---|---|---|---|
| POC-001 | Local inference foundation — EXP-001; capability inventory EXP-002 | Same model/configuration documented; correct bounded outputs; CPU/GPU/hybrid where supported; repeated measurements and no unexplained errors | RES-001.01/.03 |
| POC-002 | Distributed execution — EXP-003/004/005 | Distinguish remote whole-model execution from split compute; record actual placement and transferred bytes; compare with local baseline | POC-001 |
| POC-003 | Adaptive and resilient execution — EXP-006/007/008/009/010 | Failure detectable; recovery/recompute quantified; stale/duplicate effects rejected where applicable; placement compared to static policy | POC-002 or narrowed local simulation with explicit limits |
| POC-004 | Cognitive Fabric — EXP-011 | Shared goal survives worker change; valid results reconciled; ownership and authorization enforced; recovery cost quantified | Relevant POC-003 correctness |
| POC-005 | Minimal intent-driven vertical scenario — future EXP IDs assigned before design | User can complete bounded task without keyboard/mouse; clarify intent, cancel, inspect evidence; deny unauthorized effects; compare with text/manual control | Validated local/cognitive foundation; RES-002 |
| POC-006 | AI-native OS feasibility — future EXP IDs assigned before design | Compare Linux user-space route and alternative architecture; demonstrate a specific needed system-level improvement; independent driver feasibility gate before GPU-native kernel claims | RES-003; relevant prior evidence |

POC-006 is a research branch, not a mandatory path to POC-005. A future independent kernel is an ambitious option requiring dedicated evidence; a booting emulator alone cannot validate drivers, GPU access or real performance. No new POC implementations are authorized.

## EXP-001 proposed test inventory (design pending)
| ID | Test intent | Evidence |
|---|---|---|
| EXP-001-T01 | Verify environment and backend compatibility | Versioned CPU/GPU/OS/runtime inventory, model identity and quantization |
| EXP-001-T02 | CPU-only baseline | Confirmed placement, timing, peak RAM, output validity |
| EXP-001-T03 | GPU-accelerated baseline | Confirmed placement, timing, peak VRAM, output validity |
| EXP-001-T04 | Hybrid CPU/GPU where supported | Confirmed partition/placement, timing and memory overhead |
| EXP-001-T05 | Cold vs warm execution and repeated trials | Model load, prefill/decode, TTFT where measurable, variability |
| EXP-001-T06 | Resource constraints and repeatability | No unexplained failures, host reserve, thermal/power observations, reproducible commands |
| EXP-001-T07 | Output and evidence validation | Fixed inputs, validated result criteria, raw outputs and manifest; document backend numerical differences |

Numeric sample counts, model/hash, prompt corpus, output token limits, memory ceilings, repeatability tolerances and validation thresholds must be predeclared in the EXP-001 design after evidence review and before running. No assumed performance superiority; failed or unsupported tests must be recorded.

## Gates and resource discipline
G0: owner reviews plan. G1: narrowly sufficient research and feasibility evidence. G2: experiment design, test cases, baseline, resource ceilings, stop conditions and explicit approval. G3: run and preserve raw evidence, including negative outcomes. G4: review results; retain, iterate, narrow, pause, pivot or reject. No next POC without reviewing its prerequisites.

Each experiment or feature record must contain the ten items required by project instructions: ID, objective/hypothesis, requirements/constraints, proposed architecture, plan, tests/acceptance, resources, evidence, conclusions/limitations and documentation updates. Automated tests and benchmarks where feasible; no custom harness unless needed. Use existing tools and commands first.

## Low-token collaboration protocol
- Sessions have one bounded goal and one next action. Research answers prioritize primary sources and decision-relevant findings, not exhaustive lists.
- Keep a concise decision log, evidence index and current next step; do not resend the entire baseline every turn.
- Show only changes, blockers, decisions and proposed next work in chat. English Markdown is the durable record; Spanish discussion is concise by default.
- Keep raw logs as files; report key metrics and anomalies in chat. Do not paste long outputs unless requested.
- Approve scope before costly or lengthy research; stop expanding once sufficient evidence exists for the next gate.
- Do not presume an exact remaining token allowance or promise savings. Defer nonessential surveys, visual assets, abstractions and premature implementation.

## Next actionable step
Owner review of this plan, then RES-001.01 + the relevant subset of RES-001.03: compare Ollama (existing reference) and llama.cpp/GGML (candidate for controlled measurements), check documentation for NVIDIA/WSL2 compatibility, select a proposed minimal model/workload and write EXP-001 design. Only then request execution approval. RES-002 and RES-003 remain active research directions; no large secondary studies are required to start EXP-001.

## Cross-cutting platform requirement

Apply D-015 (docs/DECISIONS.md) and the kernel independence requirements in docs/ARCHITECTURE_PRINCIPLES.md. Linux/WSL2 is the initial research platform; kernel replaceability and continued hardware access are design objectives from the outset. Record platform coupling and migration risks before adopting dependencies. RES-003.03/.04/.12 owns driver and kernel portability feasibility; no kernel implementation is authorized by this requirement.

## EXP-001 diagnostic status — 2026-12-20 (0.1.4-draft)

See the [diagnostic addendum](../experiments/EXP-001/EXP-001_Diagnostic_Addendum_PROB-001.md) and [PROB-001/WA-001](PROBLEMS_AND_WORKAROUNDS.md). CUDA smoke and CPU mitigation are observed; controlled thread sweep, full formal baseline, hybrid, repeatability and output validation remain pending. Keep current test IDs and acceptance gates; review a proposed manifest amendment before formal measurement.

## COMM-001 checkpoint — 0.1.5-draft

PROB-001 controlled CPU-only diagnostic reproduction met the candidate WA-001 mitigation gate on MAXIOMEN at eight and sixteen threads. This is not formal EXP-001 acceptance or a selected thread profile. Root cause, sustained workload performance, actual heterogeneous placement and formal resource measurements remain unresolved. See the PROB-001/WA-001 records, EXP-001 diagnostic addendum and community report. No new architecture decision or hardware expenditure.

## 0.1.6 checkpoint — 2026-12-21

45/45 synthetic samples, nine measured service blocks and 63/63 valid service requests collected; actual CPU/GPU/hybrid placement checks passed. Hybrid pp512 CV 10.69% exceeds the independent pp/tg threshold; shared-memory attribution remains OPEN. Operator verified 18 directory ledgers. See EXP-001_Results_20261221.md for the complete gate overlay, resource measurements, failures, and evidence limitations. No formal acceptance, final stack, universal tuning rule or cross-node inference claim. Earlier status text is historical and superseded by this checkpoint for current progress.

## Release-readiness governance — IP & Open Source Compliance
Owner agreed to add a cross-cutting workstream (2026-12-21), not to choose a product license or business model. Maintain third-party license/dependency register and ownership provenance, review contributor governance and generate a validated SBOM before distribution; obtain qualified legal review where necessary. See docs/compliance/ and roadmap. Keep personal research independent of employer/client code, devices and confidential information.

## 0.1.7 checkpoint — 2026-12-21

Owner-approved EXP-001 **Accepted with Limitations**. See [qualified closure](../experiments/EXP-001/EXP-001_Closure_20261221.md) for gates and preserved negative results. The original hybrid mixed pp512 remains INCONCLUSIVE; compliant isolated replacement CV 6.198% passes targeted repeatability only. T07 fixed contract replay 63/63 PASS; T01 provenance and T06 attribution limitations remain. Earlier status overlays are historical. EXP-002 [capability discovery proposal](../experiments/EXP-002/EXP-002_Research_Proposal.md) is awaiting design/execution approval; no new stack or scheduler selected.

## 2026-12-26 intake checkpoint and January proposal

The [baseline reconciliation and pending registrations](BACKLOG_INTAKE_20261226.md) supersede earlier status text, not formal protocol gates. Actual POC-001 is the closed interaction prototype; the table's earlier POC-001 foundation mapping is historical/proposed. Do not infer that dependent POCs passed, renumber them, or redefine EXP-003 as persistent memory retrieval. EXP-003 remains the remote inference candidate, not started. Owner acceptance of EXP-002 is limited to exploratory assistant reuse and broader reuse requires a separate review. The [January plan](JANUARY_2027_EXECUTION_PROPOSAL.md) is a proposal for owner approval (single bounded local/logical-remote inference demonstration); no new experiment or implementation authorized. New pending tracks RES-001.14/.15/.16 and RES-002.13 are documented in the intake; later work remains evidence-gated.
