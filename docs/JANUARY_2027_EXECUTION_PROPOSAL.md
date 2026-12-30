# AlbertIQ — January 2027 execution proposal

Date: 2026-12-26 | Status: DRAFT — OWNER REVIEW REQUIRED
Baseline: [backlog intake](BACKLOG_INTAKE_20261226.md), [roadmap](RESEARCH_ROADMAP.md), prior EXP-001/002 qualified closures and POC-001 closure. No new implementation, experiment execution, purchase or stack decision is approved here.

## 1. January outcome

By 31 January 2027, aim for one bounded, demonstrable **local vs remote inference vertical slice** under EXP-003: a requester submits a versioned inference request to an independently scoped worker/service through a local or logical-node communication boundary; worker returns a validated result or honest failure, with resource/latency evidence. Compare against an equivalent local baseline. Use existing MAXIOMEN, a single loaded compatible model, and existing tools where possible. Do not perform actual model partitioning in this slice. Do not claim independent physical network performance, collective reasoning improvement, POC-002 completion or production qualification from loopback experiments. If a meaningful comparison is not feasible within constraints, deliver a reproducible reduced-scope result with the blocker and next decision, not a falsely green experiment.

Why this outcome: EXP-001 established qualified local baseline; EXP-002 exposed capability and provenance constraints; POC-001 revealed process-tree accounting and model residency coupling. Resolving a small provider/worker boundary advances the foundational distributed architecture while keeping the Computer handoff available for later. The EXP-002 owner acceptance was scoped specifically to exploratory assistant reuse; use its observations as design evidence, and obtain explicit approval plus prerequisite evidence review for any broader reuse in EXP-003. No worker design, threshold or stack decided in this plan.

## 2. Backlog priority proposal

Qualitative ordering uses contribution to the DCOS objective, dependency unblocking, feasibility on existing hardware, risk, resource/time cost and visible measurable outcome. Unknowns remain unknown. P0 = January candidate; P1 = next dependent research; P2 = later; D = deferred. These labels are proposal-level, not rewrites of historical research-priority tables. Review only one active experiment at a time.

| Work | Proposed priority | Rationale / gate | Relative effort |
|---|---|---|---|
| Reconcile baseline/current status and define EXP-003 design | P0 | Dependency and resource gates; no reruns of closed experiments by default | Small/medium |
| EXP-003 remote inference (logical request/service boundary, matched local baseline) | P0 | Direct next foundational deliverable; define controls, limits, measured placement and valid output first | Medium |
| Scoped resource isolation/admission review, PROB-006, RES-001.03/.06/.07/.11, RES-003.03/.07/.10 | P0 only as needed for EXP-003 design | Establish safe worker boundary; do not rewrite collector or scheduler as separate build | Medium |
| RES-001.01/.04/.05/.12 and RES-003.09/.12 | P0 narrow just-in-time review | Reuse/configure existing service, transport, security and portability constraints | Small |
| EXP-005 communication cost (only if sufficient EXP-003 evidence; actual independent network deferred) | P1 | Quantify transport overhead; no premature scale inference | Medium |
| EXP-004 split model; RES-001.02/.04/.06; RES-003.02/.04/.05/.06 | P1 | Actual partitioning and memory/cache tradeoffs; hardware and compatibility gate, not a remote-call demo | High |
| EXP-006/007 (RES-001.08/.10/.12), recovery and fault handling | P1 | Establish explicit failure evidence and durable/compatible recovery; a simple timeout in EXP-003 is not formal recovery | Medium/high |
| EXP-008/009/010 (RES-001.05/.07/.09/.11; RES-003.07/.09/.10/.11) | P1/P2 | Dynamic membership/placement and topology compare with static after request, failure and capacity prerequisites | High |
| EXP-011 and relevant RES-001.10/.14/.15/.16; cognitive cooperation | P2 | Collective quality, semantics and continuity require reliable task boundaries, meaningful controls and deterministic authority; reading leads can be parked | High |
| RES-002.01–.12 / Computer and POC-005 | P2 | Closed POC-001 provides handoff; do not resume voice polish before approved foundations | Medium/high |
| RES-003.01/.08/.12 deeper OS/kernel, system storage, kernel migration and POC-006 | D except dependency-related review | Need measured requirement and credible driver/security/portability baseline first | High |
| RES-002.13 personal cognitive scheduling; INTAKE-20261226-01 federated adaptation; INTAKE-20261226-02 facility-energy ideas | D | Separate hypotheses, consent/security and resource prerequisites; not required for January | Unknown/high |
| IP, dependency provenance, licensing, security and reproducibility | Cross-cutting | Mandatory relevant safeguards; no broad compliance program expansion for this slice | As needed |

Existing POC-002/003/004/005/006 labels in EXECUTION_PLAN remain proposed capability mappings; no new implementation approval or formal completion is implied. The historical POC-001 foundational mapping is distinct from actual closed POC-001 interaction work; use EXP IDs for prerequisite checks. The roadmap remains EXP-003 → EXP-004/005 → later stages as justified; order of later work remains subject to evidence, not this draft.

## 3. Proposed calendar and gates

The owner's actual hours per week were not supplied. Windows are tentative and flex with work/life availability; no exact effort in hours or commitment inferred. Use minimal single-work-item scope with asynchronous documentation, leave buffer for unexpected failures. If dates slip, narrow to logical remote call and evidence, not extra feature work.

| Window | Focus | Exit deliverable |
|---|---|---|
| Jan 1–10 | Agree priority, inspect EXP-001/002 limitations & PROB-006, investigate existing inference-serving mechanisms; prepare EXP-003 design | Owner-reviewed hypothesis, local control, communication topology, model/version/hash, selected existing tooling candidate, safe resource budgets, contract, test inventory and stop rules; execution only after approval |
| Jan 11–17 | If gate approved, configure/reuse service and thin requester using the chosen existing contract; validate bounded local/logical invocation | Repeatable commands, explicit placement and version evidence, one verified successful result and honest invalid/timeout response; no full scheduler, voice or kernel |
| Jan 18–24 | If approved baseline passes, execute controlled paired local/logical-service comparison; include overhead and guard/cleanup observation | Reproducible raw records, comparison with valid baseline, evidence integrity, latency distribution/error/resource observations, limitations; stop on guard failure |
| Jan 25–31 | Analyze, fix only a narrow verified defect if authorized; demonstrate and document | Demo command, report, disposition PASS/INCONCLUSIVE/FAIL as warranted by predeclared criteria, negative evidence, next approved question; leave buffer |

## 4. Acceptance intent for later EXP-003 design

Proposed minimum functional demonstration: same versioned request/result semantics from direct and logical remote client, independently scoped service handling requests, known model/config/backend and actual placement, outputs checked against fixed task-specific validity criteria, honest explicit failure/timeout and no unintended action, reproducible measured overhead/latency and resources. Predeclare paired repetitions/sample size, warm/cold separation, resource ceilings, deadline, success percentage, output criteria, and stopping conditions before execution. The exact numerical limits need evidence and owner approval; do not choose thresholds after seeing results. Account for parent/child and whole-node consumption; do not assume 32 GB/8 GB are free, or that observed inventory is a reservation. No concurrency assumption, no required additional hardware, no use of employer/client resources or data.

Keep physical network experiments distinct from same-host logical nodes. If machine repair later yields a stable independent MSI, physical validation would be separately proposed; not required for the January outcome. No hardware purchase, Azure spend, training or proprietary provider dependency required by this plan.

## 5. Owner decisions needed before work

1. Confirm EXP-003 as January's primary outcome, rather than extending Computer or attempting split-model work first.
2. Confirm actual available weekly time and preferred demonstration workload. Choose a fixed workload already supported by the qualified local context or a documented matched replacement only after compatibility review.
3. Approve a narrow design/research scope and any necessary entry-gate evidence gap closure; later approve execution protocol and changes explicitly.

Until then, all dates and priorities are proposed. New ideas go into intake for review; only an explicitly justified change can displace agreed work. Finish and document the current bounded investigation before moving to its dependent experiment.
