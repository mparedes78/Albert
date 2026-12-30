# WA-001 — Process-scoped OpenMP waiting policy for CPU inference on MAXIOMEN

**Date:** 2026-12-20 | **Problem:** PROB-001 (extreme CPU thread scaling slowdown)  
**Status:** mitigation repeatedly observed in controlled tg8 diagnostics; formal baseline pending.  
**Applies to:** MAXIOMEN / Ubuntu 24.04 WSL2 / llama.cpp b13368 (7b923e60a) / CPU-only package / Qwen3-4B-Q4_K_M.

## Trigger and evidence

At 8 threads with GGML polling already disabled, the default, observed GNU OpenMP spin count of 300000 produced 0.16 t/s; 16 threads with default settings previously timed out. Setting GOMP_SPINCOUNT=0 yielded 8.53 t/s at 8 threads (53.31x in a single A/B observation) and 6.68 t/s at 16 threads. See PROB-001 for complete investigation, environment, failures, research and limitations. The root cause is not confirmed.

## Prerequisites

- Existing SHA-256-verified CPU package and same model in EXP-001 artifacts; preserve the CUDA installation.
- AC power, fixed owner-approved OMEN Performance profile (no overclock), competing workloads closed, equivalent thermal/idle state; record actual environmental profile and resource telemetry before formal runs.
- Run within EXP-001 resource limits. Diagnostic timeout 60 s; one invocation at a time.
- No driver installation, WSL configuration modification, system-wide environment export, source patch or permanent settings change.

## Complete reproduction and verification commands

Run each block from the existing Ubuntu WSL2 shell. The control uses the existing default spin count, not a forced 300000; verify current effective value first. The benchmarks use synthetic generation and are not text-correctness checks.

```bash
cd ~/AlbertIQ/experiments/EXP-001/artifacts/runtime/cpu-b13368/llama-b13368
ldd ./libggml-cpu-alderlake.so | grep -Ei 'libgomp|libomp|libiomp' || true
OMP_DISPLAY_ENV=VERBOSE LD_LIBRARY_PATH="$PWD" \
./llama-bench --help 2>&1 | head -n 65
lscpu
grep Cpus_allowed_list /proc/self/status
```

**Control D07:** 8 threads, poll=0, no override (observed 0.16 t/s).

```bash
cd ~/AlbertIQ/experiments/EXP-001/artifacts/runtime/cpu-b13368/llama-b13368
LD_LIBRARY_PATH="$PWD" \
timeout 60s ./llama-bench \
  -m "$HOME/AlbertIQ/experiments/EXP-001/artifacts/Qwen3-4B-Q4_K_M.gguf" \
  -dev none -ngl 0 -nkvo 1 -nopo 1 \
  -t 8 --poll 0 -p 0 -n 8 -r 1 --no-warmup --progress
echo "Exit code: $?"
```

**V01:** 8 threads, identical workload with process-scoped override.

```bash
cd ~/AlbertIQ/experiments/EXP-001/artifacts/runtime/cpu-b13368/llama-b13368
GOMP_SPINCOUNT=0 LD_LIBRARY_PATH="$PWD" \
timeout 60s ./llama-bench \
  -m "$HOME/AlbertIQ/experiments/EXP-001/artifacts/Qwen3-4B-Q4_K_M.gguf" \
  -dev none -ngl 0 -nkvo 1 -nopo 1 \
  -t 8 --poll 0 -p 0 -n 8 -r 1 --no-warmup --progress
echo "Exit code: $?"
```

**V02:** 16 threads, mitigation functional check.

```bash
cd ~/AlbertIQ/experiments/EXP-001/artifacts/runtime/cpu-b13368/llama-b13368
GOMP_SPINCOUNT=0 LD_LIBRARY_PATH="$PWD" \
timeout 60s ./llama-bench \
  -m "$HOME/AlbertIQ/experiments/EXP-001/artifacts/Qwen3-4B-Q4_K_M.gguf" \
  -dev none -ngl 0 -nkvo 1 -nopo 1 \
  -t 16 --poll 0 -p 0 -n 8 -r 1 --no-warmup --progress
echo "Exit code: $?"
```

| Check | Diagnostic acceptance | Observed |
|---|---|---|
| V01 | Exit 0, valid CPU tg8 row before 60 s; compare D07 | PASS, 8.53 t/s |
| V02 | Exit 0, valid CPU tg8 row before 60 s | PASS, 6.68 t/s |
| V03 | Three measured samples at each of 1,2,4,6,8,12,16 threads, positive finite rates and captured status | PENDING |
| V04 | Repeated controlled A/B; record variability and timeouts, no undocumented parameter changes | PENDING |
| V05 | Formal EXP-001 T02–T07 and approved manifest; CPU/GPU/hybrid regression and correctness evidence | PENDING |

**V03 — pending diagnostic sweep** (120 s maximum; command supplied in the project chat, not yet observed). Saves the full terminal stream locally. Run on AC/Performance and comparable idle conditions.

```bash
(
cd ~/AlbertIQ/experiments/EXP-001/artifacts/runtime/cpu-b13368/llama-b13368 || exit 1
LOG="$HOME/AlbertIQ/experiments/EXP-001/artifacts/CPU_thread_sweep_$(date -u +%Y%m%dT%H%M%SZ).log"
GOMP_SPINCOUNT=0 LD_LIBRARY_PATH="$PWD" \
timeout 120s ./llama-bench \
  -m "$HOME/AlbertIQ/experiments/EXP-001/artifacts/Qwen3-4B-Q4_K_M.gguf" \
  -dev none -ngl 0 -nkvo 1 -nopo 1 \
  -t 1,2,4,6,8,12,16 --poll 0 -p 0 -n 8 -r 3 \
  --no-warmup --progress 2>&1 | tee "$LOG"
status=("${PIPESTATUS[@]}")
echo "Benchmark exit code: ${status[0]}"
echo "Log writer exit code: ${status[1]}"
echo "Evidence: $LOG"
exit "${status[0]}"
)
```

## Rollback / review

The assignment preceding the command is process-scoped. End the test and omit GOMP_SPINCOUNT=0 on the next invocation to restore the inherited/default setting. Do not edit the shell profile or global environment. If the setting was independently exported, inspect inherited environment and restore the prior value rather than unconditionally changing it. If a future runtime, host or model changes, remeasure and reapprove the profile. Native Windows/no-OpenMP builds remain potential comparison controls, not validated fixes.

No architectural implementation, universal patch or formal benchmark acceptance is implied.

## 0.1.5-draft evidence update (COMM-001)

The controlled V04 A/B diagnostic (three invocations per setting, fixed poll=0, CPU-only b13368, tg8, no warmup, 60 s cutoff) met its candidate mitigation gate at eight and sixteen threads. Eight-thread medians: 0.1685 vs 8.0268 t/s (47.628x); sixteen-thread controls timed out 3/3, treatment completed 3/3 (median 5.4767 t/s). Four-thread spin-zero median 9.1395 t/s was the highest measured cell median. The separate broader V03 sweep and formal EXP-001 acceptance remain pending; no universal scaling, confirmed mechanism or permanent policy claim. Evidence was reprocessed after a runner schema error (PROB-002); all original and derived checksums passed per operator. Raw evidence is retained on MAXIOMEN; this archive contains a transcription only.

## 0.1.6 checkpoint — 2026-12-21

45/45 synthetic samples, nine measured service blocks and 63/63 valid service requests collected; actual CPU/GPU/hybrid placement checks passed. Hybrid pp512 CV 10.69% exceeds the independent pp/tg threshold; shared-memory attribution remains OPEN. Operator verified 18 directory ledgers. See EXP-001_Results_20261221.md for the complete gate overlay, resource measurements, failures, and evidence limitations. No formal acceptance, final stack, universal tuning rule or cross-node inference claim. Earlier status text is historical and superseded by this checkpoint for current progress.
