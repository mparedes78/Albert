# RES-003 — AI-Native Operating System Architecture
Status: Proposed research program, no implementation authorized.
Objective: investigate a full AI-native OS foundation designed for modern heterogeneous hardware; start practical experiments on Linux, compare an independent native architecture as an ambitious evidence-gated alternative. NVIDIA first because available; other hardware vendors and accelerators are future portability research, not promised support.

| Track | Focus |
|---|---|
| RES-003.01 | Kernel architecture |
| RES-003.02 | GPU-centric operating systems |
| RES-003.03 | Heterogeneous hardware abstraction |
| RES-003.04 | Accelerator and device drivers |
| RES-003.05 | Tensor and graph execution models |
| RES-003.06 | Memory and data architecture |
| RES-003.07 | Cognitive and computational scheduling |
| RES-003.08 | Semantic storage |
| RES-003.09 | Interprocess and inter-node communication |
| RES-003.10 | Security, isolation and resource enforcement |
| RES-003.11 | Hardware/software co-design |
| RES-003.12 | Kernel independence and portability |

First research output: compare existing Linux, AI runtime, modified system, hybrid and native kernel routes; identify driver dependencies, compatibility risks and falsifiable reasons to move functionality below user space. Deterministic mechanisms enforce permissions and integrity independently of LLM results. NVIDIA/CUDA access outside supported platforms is not established. Do not design a new kernel until a specific need and credible driver strategy are demonstrated. See docs/EXECUTION_PLAN.md.

## D-015 feasibility work and acceptance gates

- RES-003.03: inventory CPU, GPU, NPU, storage, network and peripheral capability boundaries; identify portable contracts and platform-specific services.
- RES-003.04: map NVIDIA kernel modules, user-space driver/runtime, firmware, device interfaces, DMA/IOMMU, interrupts, memory mapping and synchronization dependencies; evaluate AMD/Intel and other hardware paths as relevant. Record source availability, licensing and redistribution constraints. Open kernel modules do not establish portability of the full CUDA stack.
- RES-003.12: compare modified Linux, hybrid Linux services, Linux compatibility layers and native ports. Record ABI/API compatibility, isolation, performance overhead, maintenance and rollback risks.

Gate A (desk research): dependency matrix and credible alternatives, explicit unknowns and no-go conditions. Gate B (supported-platform baseline): reproducible device discovery, compute correctness, resource measurements and error handling. Gate C (future alternative-kernel validation): demonstrate equivalent supported device capabilities, correctness, isolation, reset/recovery and measured overhead against Gate B on appropriate hardware. Thresholds require baseline evidence and owner approval. WSL2 results do not validate native Linux or an alternative kernel. No new kernel work before feasibility review.

## 2026-12-26 candidate scope references

Existing .03/.05/.06/.07/.09/.10/.11 cover capability-aware cooperative computing, scoped resource/agent isolation, resource admission, and topology/coordination comparisons. Do not introduce a second hardware/OS program or new kernel implementation. PROB-006 documents a real integration guard stop; see [problem record](../../docs/problems/PROB-006_POC_Resource_Scope_Interference.md). Semantic organizational communication (RES-001.15) and the human protocol (RES-002.12) are distinct from this program's transport. See [intake](../../docs/BACKLOG_INTAKE_20261226.md); no schedule, platform or design change.
