# RES-001 — State-of-the-art review
Date: 2026-12-20 | Status: Proposed | Owner approval pending

## Objective
Identify existing means to realize AlbertIQ's AI-native, intent-driven interaction vision, with the immediate emphasis on a reproducible low-level distributed AI research foundation. Establish evidence for EXP-001 rather than choose a final product stack.

| Track | Priority | Focus |
|---|---|---|
| RES-001.01 | P0 | Local inference engines, benchmark tooling and model representation |
| RES-001.02 | P0 | Tensor, pipeline, layer and expert parallelism |
| RES-001.03 | P0 | Heterogeneous CPU/GPU execution, memory budgets, CUDA/WSL2 constraints |
| RES-001.04 | P0 | Distributed inference architectures and comparable systems |
| RES-001.05 | P1 | Communication, transfer, collective synchronization |
| RES-001.06 | P1 | Distributed memory, model residency, KV cache |
| RES-001.07 | P1 | Adaptive placement, DAG scheduling and cost models |
| RES-001.08 | P1 | Neural fault tolerance |
| RES-001.09 | P1 | Dynamic membership, deterministic coordination |
| RES-001.10 | P2 | Semantic task recovery and agent runtimes |
| RES-001.11 | P2 | System/hardware abstraction in distributed inference; deeper OS alternatives and accelerator integration are addressed by RES-003 |
| RES-001.12 | Cross-cutting | Security, trust, privacy and authorization |
| RES-001.13 | Deferred discovery | Cross-reference RES-002 for natural interaction and intent; define requirements now, implementation after foundational gates |

## Initial reading queue
This queue consolidates prior research references and the preliminary review; it is not an exhaustive or experimentally verified bibliography.

- llama.cpp/GGML: https://github.com/ggml-org/llama.cpp
- Ollama: https://github.com/ollama/ollama
- Petals (NeurIPS 2023): https://arxiv.org/abs/2312.08361
- EXO: https://github.com/exo-explore/exo
- Helix: https://arxiv.org/abs/2406.01566
- FlexGen: https://arxiv.org/abs/2303.06865
- DistServe: https://arxiv.org/abs/2401.09670
- vLLM: https://docs.vllm.ai/en/latest/
- NVIDIA Dynamo: https://docs.nvidia.com/dynamo/
- SGLang, LMCache, Mooncake, PyTorch Distributed, NCCL, UCX, NIXL: later comparative review.
- AIOS: https://arxiv.org/abs/2403.16971 ; agent operating layer prior art.
- GPUfs: https://doi.org/10.1145/2499368.2451169 ; accelerator-centric system prior art.
- StarPU: https://starpu.gitlabpages.inria.fr/ ; heterogeneous task scheduling.
- NVIDIA open GPU kernel modules: https://github.com/NVIDIA/open-gpu-kernel-modules ; driver constraints for later OS alternatives.
- Historical candidate references are discovery leads, not reviewed compatibility claims.

## Evaluation method
For every source capture evidence ID, publication/version/commit, date, mechanism, prerequisites, topology, supported hardware/OS, workload, baseline, data and metrics, limitations, reproducibility, licensing, maintenance, security, contrary evidence and relevance to an AlbertIQ requirement. Label VERIFIED, REPORTED, OBSERVED, HYPOTHESIS, ASSUMPTION or UNKNOWN. A reported benchmark is not an AlbertIQ observation.

Compare existing system unchanged, reuse/configuration, integration, extension and custom build; evaluate value, novelty, feasibility, performance, complexity, cost, security, reversibility and evidence confidence. Do not score unknowns as zero or aggregate unexplained ratings. Do not average away hard blockers.

## Closure
P0 closure requires a supported, feasible candidate baseline, a relevant workload proposal, explicit compatibility unknowns and a draft experiment protocol. Later tracks can remain open. Record no-go alternatives and follow-on research. No experiment has been run.

## Cross-cutting platform requirement

Apply D-015 (docs/DECISIONS.md) and the kernel independence requirements in docs/ARCHITECTURE_PRINCIPLES.md. Linux/WSL2 is the initial research platform; kernel replaceability and continued hardware access are design objectives from the outset. Record platform coupling and migration risks before adopting dependencies. RES-003.03/.04/.12 owns driver and kernel portability feasibility; no kernel implementation is authorized by this requirement.

## 2026-12-26 pending research registration

| Track | Status | Focus |
|---|---|---|
| [RES-001.14](RES-001.14_Cooperative_Cognitive_Reasoning.md) | Pending; later | Independent-model cooperative reasoning, roles and quality/cost comparison |
| [RES-001.15](RES-001.15_Semantic_Communication_Interoperability.md) | Pending; later | Designed/hybrid/emergent semantic communication across changing providers |
| [RES-001.16](RES-001.16_Organizational_Continuity.md) | Pending; later | Durable evidence, obligations, dissent and handover across replacement |

Existing .03/.06/.07/.11 encompass hardware-aware cooperative workloads, resource ownership and scheduling; .05/.07/.09/.10 encompass topology and adaptive coordination. No new experiment IDs or duplicated tracks for these ideas. Preserve distinction between task cooperation, true partitioned neural inference and distributed training. See [intake mapping](../../docs/BACKLOG_INTAKE_20261226.md). Earlier no-experiment status is historical; EXP-001/002 status follows their closure records. Existing track priorities unchanged pending owner review.
