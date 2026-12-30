# Resource budgets and measurement

No performance budget has been measured yet. Use resource limits as experimental inputs, not promises. Establish the local baseline before selecting numeric performance targets.

| Metric | Unit / definition |
|---|---|
| Throughput | output tokens/s; record batch size and concurrency |
| TTFT | elapsed time to first token, ms |
| Inter-token latency | ms/token, distribution including p50/p95 |
| End-to-end latency | ms or seconds per completed request or goal |
| CPU/GPU memory | peak host RAM and device VRAM, MiB |
| Network cost | transferred bytes/token and bytes/request |
| Energy efficiency | output tokens/joule only with credible energy measurement |
| Scaling | speedup versus identical local baseline; distinguish throughput from latency |
| Failure detection / recovery | elapsed seconds, state lost, rework tokens/time |
| Correctness | expected result, validated artifacts, rejected duplicates/conflicts |
| Reuse cost | custom lines/modules and integration/dependency complexity |

Record power profile, thermal state, GUI/OS VRAM overhead, model file and quantization, prompt and context length, batch, engine/runtime versions, backend, clocks if relevant, protocol, topology and artificial network settings. Use repeated trials and report variability. For CPU/GPU split experiments, memory and PCIe traffic may dominate. Logical nodes share host hardware; never report aggregate virtual limits as physically available memory.

Initial host has 32 GiB installed RAM, 8151 MiB GPU VRAM reported, and a roughly 1 TB SSD. Sample GPU idle consumption was 1736 MiB. These are observations, not guaranteed usable experiment limits. Avoid oversubscribing shared resources; keep reserve for the host and record actual utilization. Exact per-process budgets and thresholds are TBD after EXP-001.

## EXP-001 diagnostic resource observations — 2026-12-20

See [PROB-001](problems/PROB-001_OpenMP_CPU_Stall_WSL2.md). Guest snapshot: 15 GiB RAM, 14 GiB available, 4 GiB swap with zero used at sampling. Artifact footprint after CPU runtime: 3.6 GiB (reported), below the protocol's 5 GiB artifact limit. Prior guest disk availability: 951 GiB; host backing-volume reserve not reverified. No formal per-run RAM/VRAM/power/thermal peaks were recorded. Keep original protocol reserves; record AC/power profile and actual telemetry in future runs. Diagnostic bounds were 60 s per short CPU test and proposed 120 s for thread sweep; not substitutes for formal protocol limits.

## COMM-001 checkpoint — 0.1.5-draft

PROB-001 controlled CPU-only diagnostic reproduction met the candidate WA-001 mitigation gate on MAXIOMEN at eight and sixteen threads. This is not formal EXP-001 acceptance or a selected thread profile. Root cause, sustained workload performance, actual heterogeneous placement and formal resource measurements remain unresolved. See the PROB-001/WA-001 records, EXP-001 diagnostic addendum and community report. No new architecture decision or hardware expenditure.

## 0.1.6 checkpoint — 2026-12-21

45/45 synthetic samples, nine measured service blocks and 63/63 valid service requests collected; actual CPU/GPU/hybrid placement checks passed. Hybrid pp512 CV 10.69% exceeds the independent pp/tg threshold; shared-memory attribution remains OPEN. Operator verified 18 directory ledgers. See EXP-001_Results_20261221.md for the complete gate overlay, resource measurements, failures, and evidence limitations. No formal acceptance, final stack, universal tuning rule or cross-node inference claim. Earlier status text is historical and superseded by this checkpoint for current progress.

### WSL2 collection-specific envelope — owner-approved 2026-12-21
Retain original RAM/physical VRAM/disk/paging/thermal limits. Synthetic v4 GPU/hybrid and service v3 (all modes) use provisional 256 MiB incremental shared-GPU-memory collection budget, with 16 MiB screening retained for review. CPU synthetic v3 rule preserved. Not a universal budget, not a formal T06 PASS, not automatically applicable on native Linux or a future kernel. See WA-004. Shared attribution remains a required review item.

## 0.1.7 checkpoint — 2026-12-21

Owner-approved EXP-001 **Accepted with Limitations**. See [qualified closure](../experiments/EXP-001/EXP-001_Closure_20261221.md) for gates and preserved negative results. The original hybrid mixed pp512 remains INCONCLUSIVE; compliant isolated replacement CV 6.198% passes targeted repeatability only. T07 fixed contract replay 63/63 PASS; T01 provenance and T06 attribution limitations remain. Earlier status overlays are historical. EXP-002 [capability discovery proposal](../experiments/EXP-002/EXP-002_Research_Proposal.md) is awaiting design/execution approval; no new stack or scheduler selected.

## 2026-12-26 POC integration finding — PROB-006

Observed concurrent diagnostic rejected at guest-collector-rss-budget; the 128 MiB collector-tree limit includes caller descendants, whereas resident STT worker reported ~0.9 GB RSS. Subsequent device-wide free VRAM 473 MiB below existing 1024 MiB guard is a distinct risk, not the recorded stop reason. Isolated deterministic query with Qwen stopped succeeded. See [PROB-006](problems/PROB-006_POC_Resource_Scope_Interference.md) and [Computer handoff](ALBERT_COMPUTER_MODULE_RESEARCH_HANDOFF.md). Future work must validate scoped worker and whole-node accounting, not raise historical EXP-002 thresholds. Exact rejected RSS attributable bytes, isolated resource effects and permanent fix not established. No new envelopes or approved budgets.
