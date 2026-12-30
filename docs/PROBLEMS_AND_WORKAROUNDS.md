# Problems and workarounds register

Version: 0.1.6-draft | Date: 2026-12-21

This operational register separates environment/runtime failures, diagnostic evidence and reversible workarounds from permanent architecture decisions. A mitigation can pass functional verification while the problem remains open. New records should include infrastructure/build identity, reproduction and expected/observed behavior, failed tests, primary-source investigation, workaround/rollback, verification matrix, evidence references and unresolved gates.

| Problem | Context | Status | Workaround |
|---|---|---|---|
| [PROB-001](problems/PROB-001_OpenMP_CPU_Stall_WSL2.md) | EXP-001: severe multithreaded CPU decode slowdown in WSL2 | Open; repeated diagnostic mitigation demonstrated; root cause and formal validation pending | [WA-001](workarounds/WA-001_OpenMP_Spin_Count_WSL2.md) |
| CUDA device discovery initially empty | EXP-001: WSL2 CUDA backend discovery | Device recognition and smoke inference demonstrated; root cause and formal placement validation pending | [WA-002](workarounds/WA-002_CUDA_Library_Discovery_WSL2.md) |
| [PROB-002](problems/PROB-002_Benchmark_JSONL_Schema_Mismatch.md) | Community A/B JSONL parser schema mismatch | Corrected locally; original output revalidated, v2 unit tests passed | Versioned parser correction; preserve original evidence |
| [PROB-003](problems/PROB-003_Thermal_Telemetry_False_Positive.md) | Thermal-state parsing false positive | Corrected; regression and subsequent collection verified | [WA-003](workarounds/WA-003_Thermal_State_Parsing.md) |
| [PROB-004](problems/PROB-004_Shared_GPU_Memory_Attribution.md) | WSL shared GPU memory attribution | Collection mitigation observed; attribution OPEN | [WA-004](workarounds/WA-004_Shared_Memory_Budget.md) |
| [PROB-005](problems/PROB-005_Missing_Service_Placement_Evidence.md) | Default server logs insufficient for placement | Corrected instrumentation; subsequent validators passed | [WA-005](workarounds/WA-005_Service_Placement_Logging.md) |

No formal EXP-001 result or permanent CPU scheduling policy has been accepted.

## 2026-12-26 additional open issue

| Problem | Context | Status | Observed reversible workaround |
|---|---|---|---|
| [PROB-006](problems/PROB-006_POC_Resource_Scope_Interference.md) | POC-001 resident STT/LLM and EXP-002 diagnostic resource interference | OPEN; tree-scope RSS stop observed; separate free-VRAM risk | Owner stopped Qwen and used deterministic text-only query without resident STT child in caller tree; result PASS in isolation |

This does not modify formal acceptance of EXP-001 or EXP-002.
