# Decision register

This is a recovered decision log, not a set of completed architecture decision records (ADRs). Status describes agreement in the design discussion; proposed designs still require experiments.

| ID | Status | Direction |
|---|---|---|
| D-001 | Agreed direction | Start experimental; focus on low-level distributed AI before OS UX |
| D-002 | Agreed direction | Treat the network as a cognitive organization, not just pooled hardware |
| D-003 | Agreed direction | Goals and knowledge persist independently of temporary node responsibility |
| D-004 | Agreed direction | Nodes may leave, join, assist and reconcile rather than lose all work |
| D-005 | Agreed direction | Modular, model-independent runtime; replace models without kernel rebuild |
| D-006 | Agreed direction | Reuse existing code and technologies before implementing custom components |
| D-007 | Agreed direction | Start on available hardware; no mandatory purchase |
| D-008 | Preferred initial approach | Linux base, NVIDIA-oriented experimentation; optional future microkernel |
| D-009 | Agreed long-term UX | Intent-first, voice-first, collaborative prompting; user retains control |
| D-010 | Proposed architecture | Cognitive plane separate from deterministic coordination/security plane |
| D-011 | Proposed mechanism | Semantic checkpoints, leases, fencing and idempotent effects |
| D-012 | Proposed experiment setup | WSL2 independent Linux environment, containers, fault injection |
| D-013 | Provisional | AlbertIQ OS / Albert OS naming; DCOS as descriptive term |
| D-014 | Deferred | Distributed training, full desktop, commercial model and kernel implementation |
| D-015 | Owner-directed requirement | Kernel replaceability and hardware ecosystem compatibility as cross-cutting design constraints; implementation and compatibility remain evidence-gated |

## Questions for review

1. Which low-level workload is the smallest useful benchmark? Select model, engine, quantization and deterministic prompts.
2. Which problem is the primary differentiator: elastic inference placement, inference recovery, heterogeneous performance, or durable cognitive cooperation? Rank them; do not attempt all simultaneously.
3. What semantics distinguish a goal, task, inference request and checkpoint? Which state survives a node restart, and what can be recomputed cheaply?
4. Which topology and ownership model is needed for early experiments? What should happen without quorum or during partition?
5. What compatibility boundaries are required for model swapping? Which outcomes can be verified automatically?
6. What constitutes enough improvement to justify custom code and further investment? Define thresholds after baseline, rather than invent targets.
7. What current projects already implement parts of the vision? Review primary sources, licensing and security posture.
8. What hardware can be used for genuine cross-node tests? No assumption of a future purchase.
9. What authorization and data sharing boundaries apply to local/remote nodes? How are nodes and artifacts authenticated?

## ADR convention proposed

Use ADR-0001 onward when a decision is actually taken. Include date, context, options, evidence, rationale, consequences, alternatives rejected, status and rollback/review condition. Document rejected hypotheses as well as successful ones. English technical documentation, Spanish project discussion.

## D-015 — Kernel replaceability and hardware ecosystem continuity

Date: 2026-12-20. Owner direction: establish the requirement now, before further experiments. Linux/WSL2 remains the initial platform. Preserve a migration path without assuming Linux driver binaries can run on another kernel. Compare modified Linux, hybrid/isolated Linux services, compatibility layers and native driver ports under RES-003.03/.04/.12. No implementation route selected. Review when evidence exposes a hard blocker; record tradeoffs and obtain owner approval before accepting irreversible coupling.

## EXP-001 operational finding (not an ADR)

PROB-001 / WA-001 and WA-002 are tracked in [PROBLEMS_AND_WORKAROUNDS.md](PROBLEMS_AND_WORKAROUNDS.md). Use reversible environment-scoped mitigations as diagnostic candidates, not a permanent architecture choice. Evidence suggests adaptive workload-specific resource profiles merit investigation under EXP-009; no implementation decision has been taken. Any formal EXP-001 manifest amendment requires owner review. No ADR number or new D-series decision is consumed by this operational record.

## COMM-001 checkpoint — 0.1.5-draft

PROB-001 controlled CPU-only diagnostic reproduction met the candidate WA-001 mitigation gate on MAXIOMEN at eight and sixteen threads. This is not formal EXP-001 acceptance or a selected thread profile. Root cause, sustained workload performance, actual heterogeneous placement and formal resource measurements remain unresolved. See the PROB-001/WA-001 records, EXP-001 diagnostic addendum and community report. No new architecture decision or hardware expenditure.

## 0.1.6 checkpoint — 2026-12-21

45/45 synthetic samples, nine measured service blocks and 63/63 valid service requests collected; actual CPU/GPU/hybrid placement checks passed. Hybrid pp512 CV 10.69% exceeds the independent pp/tg threshold; shared-memory attribution remains OPEN. Operator verified 18 directory ledgers. See EXP-001_Results_20261221.md for the complete gate overlay, resource measurements, failures, and evidence limitations. No formal acceptance, final stack, universal tuning rule or cross-node inference claim. Earlier status text is historical and superseded by this checkpoint for current progress.

## Release-readiness governance — IP & Open Source Compliance
Owner agreed to add a cross-cutting workstream (2026-12-21), not to choose a product license or business model. Maintain third-party license/dependency register and ownership provenance, review contributor governance and generate a validated SBOM before distribution; obtain qualified legal review where necessary. See docs/compliance/ and roadmap. Keep personal research independent of employer/client code, devices and confidential information.

## 0.1.7 checkpoint — 2026-12-21

Owner-approved EXP-001 **Accepted with Limitations**. See [qualified closure](../experiments/EXP-001/EXP-001_Closure_20261221.md) for gates and preserved negative results. The original hybrid mixed pp512 remains INCONCLUSIVE; compliant isolated replacement CV 6.198% passes targeted repeatability only. T07 fixed contract replay 63/63 PASS; T01 provenance and T06 attribution limitations remain. Earlier status overlays are historical. EXP-002 [capability discovery proposal](../experiments/EXP-002/EXP-002_Research_Proposal.md) is awaiting design/execution approval; no new stack or scheduler selected.
