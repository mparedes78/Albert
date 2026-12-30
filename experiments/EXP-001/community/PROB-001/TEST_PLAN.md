# Supplementary case reproduction — PROB-001

**ID:** EXP-001-COMM-001 | **Owner:** AlbertIQ Research | **Status:** proposed, ready for local execution after owner confirmation.  
**Objective:** reproduce an existing class of thread-scaling anomalies on a different infrastructure, isolate the effect of a process-scoped GNU OpenMP spin-count override, create useful upstream evidence.

## Existing preliminary evidence

CPU-only launcher b13368, commit 7b923e60a, Qwen3-4B Q4_K_M; 8 generated tokens; 1 repetition; no warmup.

| Threads | GGML poll | Spin setting | Rate (tokens/s) | Code |
|---:|---:|---|---:|---|
| 4 | default 50 | inherited | 13.68 | 0 |
| 8 | default 50 | inherited | 0.18 | 0 |
| 8 | 0 | inherited (help process reported 300000) | 0.16 | 0 |
| 8 | 0 | 0 | 8.53 | 0 |
| 16 | default 50 | inherited | timeout at 60 s | 124 |
| 16 | 0 | 0 | 6.68 | 0 |

The cleanest single diagnostic A/B comparison is 8 threads at poll=0 (observed 53.31x). No ratio is calculated for timeouts. At 16 threads earlier tests changed both polling and OpenMP policy; new protocol fixes them independently. Do not extrapolate these values to new trials or claim repeatability.

## Hypotheses

H1: with identical model/runtime/workload/thread count and fixed GGML polling, the 0 spin-count setting mitigates the abnormal slowdown at 8 and/or 16 threads. H0: no reproducible benefit in controlled runs. H2 (context): available CPU budget, hypervisor scheduling, contention or synchronization behavior could explain sensitivity; none are proven until specific evidence is obtained.

## Experimental matrix

| ID | Threads | Control A | Treatment B | Repetitions per setting |
|---|---:|---|---|---:|
| AB04 | 4 | GOMP_SPINCOUNT=300000 | GOMP_SPINCOUNT=0 | 3 |
| AB08 | 8 | GOMP_SPINCOUNT=300000 | GOMP_SPINCOUNT=0 | 3 |
| AB16 | 16 | GOMP_SPINCOUNT=300000 | GOMP_SPINCOUNT=0 | 3 |

18 invocations, each with -p 0 -n 8 -r 1 --no-warmup --poll 0 -dev none -ngl 0 -nkvo 1 -nopo 1, CPU-only build b13368. One process per trial ensures the OpenMP environment is read at process initialization. Both settings explicit: A is the previously observed default, not a generic assumption. The operator-provided earlier default was read from a help process only, so the repeated test logs the effective setting for every invocation. Fixed model SHA-256 and package/binary fingerprints, same launcher, all other flags fixed. A/B order alternates and thread order rotates across rounds; no deliberate filesystem cache flush. Single fixed 2 s interval between trials, not guaranteed thermal equilibrium.

No parallel inference, GPU execution, arbitrary code execution, changes to affinity, WSL, power limits, drivers, swap configuration or model. Run connected to AC using consistent owner-approved OMEN Performance profile; actual profile is operator confirmed, not programmatically verified. The script checks guest available RAM, guest disk reserve, and swap growth; operator checks host reserve and thermal conditions. The diagnostic ceiling is 60 s per trial (18 min total worst case; overhead extra). Timeout is a recorded outcome, not zero speed. A 4 GiB host and 2 GiB guest RAM reserve, >=10 GiB free host backing volume and guest disk, <=5 GiB artifact footprint and <=250 MiB output budget are the relevant operational constraints. Capture guest RSS/available-memory/swap snapshots and sample guest memory during run; no complete energy, physical core placement or host thermal claim.

## Acceptance and evidence rules (predeclared)

- Each successful trial must exit 0, expose the expected effective spin count, emit one valid CPU-only benchmark JSONL record with build 13368, expected thread/poll/generation/prompt/layer settings, and finite positive avg_ts. Invalid or missing data are INVALID; do not infer a rate from duration.
- Report all 18 planned cases, including TIMEOUT, FAILED, INVALID, INTERRUPTED and NOT_RUN if stopped. Never replace timeout with 0 or omit a failure. Resource-stop evidence blocks publication until reviewed.
- Compute mean, median and sample SD for successful measurements; also report counts and timeouts. Numeric comparative ratios only where all three control and all three treatment trials completed validly. A censored control with three successful treatment observations may be described qualitatively as restoring completion. Compare only matching thread counts and explicitly labeled diagnostic workload.
- Candidate repeated mitigation: for at least one of 8/16 threads, treatment must complete 3/3, and control either completes 3/3 with treatment median at least 2x its median, or times out on at least 2/3 trials with other outcomes valid successes/timeouts. The 2x threshold is a proposed diagnostic significance gate, not a formal performance target. Mixed failures, invalid record, interrupted/partial series, insufficient evidence or uncontrolled conditions remain INCONCLUSIVE. 4-thread set is a control for normal behavior and possible overhead, not required to improve.
- Keep all raw rows and UTC timestamps; compute SHA-256 manifest and sanitized summary. If variation is extreme, repeat after reviewing environmental conditions; no selective reruns. Thermal/host conditions are manual, so publication additionally requires operator review. No statistically significant conclusion is asserted from n=3.
- No evidence about text correctness, full GPU/hybrid placement, generalized speedup, WSL2 isolated causal role or permanent patch. Formal EXP-001 T01–T07 remains separate.

## Follow-up (separate approval if needed)

If CPU quota remains unknown, compare guest cgroup v1/v2 layouts and host scheduling telemetry. Investigate adjacent builds and a native Windows CPU-only build using same model, optionally no-OpenMP build, but these alter toolchain/OS and are separate controls. Consider submitting a supplemental comment or discussion referencing the prior cases, with precise caveats. Do not post automatically.
