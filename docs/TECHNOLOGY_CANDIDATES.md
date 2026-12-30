# Technology candidates — evaluation backlog

These names came up in discussion as possible reused components. They are not a verified state-of-the-art survey, approved dependencies, or compatibility claims. Evaluate only what an experiment needs. Prefer the simplest working configuration and avoid duplicate functionality.

| Area | Candidates | Evaluation question |
|---|---|---|
| Local inference | Ollama, llama.cpp, GGML | Baseline, instrumentation, runtime extension and model support |
| GPU primitives | CUDA, NCCL | Supported platform, device topology and collective cost |
| Communication | MPI, UCX, gRPC; llama.cpp RPC | Network traffic, latency, compatibility, placement and failure behavior |
| Model distribution | PyTorch Distributed, vLLM, TensorRT-LLM, Ray | Available partitioning, heterogeneous execution and data movement |
| Native implementation | C++, Rust | Runtime integration, memory safety, FFI and profiling |
| Durable workflows | Temporal | Durable work history, retries and recovery semantics |
| Messaging | NATS JetStream | Persistent delivery, deduplication, flow control |
| Consistent state | etcd / Raft | Ownership, compare-and-set, membership, quorum |
| Private networking | libp2p, WireGuard | Discovery, authenticated communication, topology |
| Telemetry | OpenTelemetry | Trace goal/task/inference and gather metrics |
| Speech and audio (later) | openWakeWord, Whisper, Piper, PipeWire | Local audio pipeline and wake word cost |
| Semantic memory (later) | PostgreSQL / pgvector | Retrieval, access boundaries and embedding replacement |
| OS integration (later) | systemd, AppArmor, Polkit, Wayland | Service lifecycle, policy and display composition |

## State-of-the-art research tasks

Investigate existing distributed inference systems for tensor, pipeline and expert parallelism; dynamic placement, heterogeneous nodes, KV-cache management, fault tolerance and elastic membership. Survey existing agent orchestration and distributed workflow systems separately. Compare claims against primary papers, official implementation docs, reproducible code, licenses, hardware constraints and measured failure semantics. Look for overlapping prior work before claiming novelty. Verify names/trademarks separately before choosing branding.

For each candidate record version, repository and license, hardware/OS requirements, run commands, operational complexity, configurable versus custom work, metrics, supported recovery semantics, and a keep/reject decision. No external technical validation has been performed for this recovered baseline.

## Cross-cutting platform requirement

Apply D-015 (docs/DECISIONS.md) and the kernel independence requirements in docs/ARCHITECTURE_PRINCIPLES.md. Linux/WSL2 is the initial research platform; kernel replaceability and continued hardware access are design objectives from the outset. Record platform coupling and migration risks before adopting dependencies. RES-003.03/.04/.12 owns driver and kernel portability feasibility; no kernel implementation is authorized by this requirement.

## Local runtime diagnostic evidence — 2026-12-20

llama.cpp b13368/GGML CUDA and CPU synthetic inference have completed on MAXIOMEN; CPU thread scaling required a process-scoped OpenMP mitigation (see [PROB-001 and workarounds](PROBLEMS_AND_WORKAROUNDS.md)). Runtime remains a candidate; formal controlled baseline, hybrid placement, correctness and repeatability are not yet accepted. No final stack selection.

## COMM-001 checkpoint — 0.1.5-draft

PROB-001 controlled CPU-only diagnostic reproduction met the candidate WA-001 mitigation gate on MAXIOMEN at eight and sixteen threads. This is not formal EXP-001 acceptance or a selected thread profile. Root cause, sustained workload performance, actual heterogeneous placement and formal resource measurements remain unresolved. See the PROB-001/WA-001 records, EXP-001 diagnostic addendum and community report. No new architecture decision or hardware expenditure.

## 0.1.6 checkpoint — 2026-12-21

45/45 synthetic samples, nine measured service blocks and 63/63 valid service requests collected; actual CPU/GPU/hybrid placement checks passed. Hybrid pp512 CV 10.69% exceeds the independent pp/tg threshold; shared-memory attribution remains OPEN. Operator verified 18 directory ledgers. See EXP-001_Results_20261221.md for the complete gate overlay, resource measurements, failures, and evidence limitations. No formal acceptance, final stack, universal tuning rule or cross-node inference claim. Earlier status text is historical and superseded by this checkpoint for current progress.

## 0.1.7 checkpoint — 2026-12-21

Owner-approved EXP-001 **Accepted with Limitations**. See [qualified closure](../experiments/EXP-001/EXP-001_Closure_20261221.md) for gates and preserved negative results. The original hybrid mixed pp512 remains INCONCLUSIVE; compliant isolated replacement CV 6.198% passes targeted repeatability only. T07 fixed contract replay 63/63 PASS; T01 provenance and T06 attribution limitations remain. Earlier status overlays are historical. EXP-002 [capability discovery proposal](../experiments/EXP-002/EXP-002_Research_Proposal.md) is awaiting design/execution approval; no new stack or scheduler selected.
