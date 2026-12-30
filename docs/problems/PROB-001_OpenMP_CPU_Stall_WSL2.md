# PROB-001 — Extreme CPU decode slowdown with increasing OpenMP threads under WSL2

**Date:** 2026-12-20 | **Node:** MAXIOMEN (Research Node 001)  
**Scope:** EXP-001 diagnostics; RES-001.01/.03, T01/T02/T05/T06; not formal benchmark acceptance.  
**Status:** OPEN — repeated diagnostic mitigation observed; root cause and sustained formal workload validation unresolved.  
**Related:** WA-001 (process-scoped GNU OpenMP spin-count override); see the project problems and workarounds register.

## 1. Problem and hypothesis

Increasing CPU threads caused extreme token-generation degradation, rather than an ordinary small scaling loss. With the same model and CPU package, the 4-thread test generated 13.68 tokens/s, 8 threads generated 0.18 tokens/s, and 16 threads timed out. The 8-thread rate was 76 times lower in these single-run measurements. CPU inference itself is feasible; the anomaly compromises a fair baseline comparison.

Research hypotheses: CUDA offload or GPU-dependent runtime; CPU thread synchronization/oversubscription; heterogeneous core scheduling in WSL2; OpenMP busy-waiting; build-specific behavior. Root cause is not yet proven.

## 2. Environment and artifact identity

| Component | Observed configuration |
|---|---|
| Physical node | HP OMEN Slim Gaming 16-an0xxx; MAXIOMEN |
| CPU | Intel Core Ultra 9 285H; 6 P-cores, 8 E-cores, 2 low-power E-cores per Intel; 16 cores/16 threads |
| Host | Windows 11 Home, WDDM; NVIDIA KMD 621.40; CUDA UMD 13.5 |
| GPU | NVIDIA RTX 5070 Laptop 8 GB; host reports 8151 MiB, guest CUDA 8123 MiB; compute capability 12.0 |
| Guest | Independent Ubuntu 24.04 LTS WSL2; kernel previously reported 6.6.114.1; Microsoft hypervisor; 16 visible vCPUs, allowed 0–15; one NUMA node; no differentiation of P/E cores in lscpu output |
| RAM | 32 GiB installed; guest snapshot 15 GiB total, 14 GiB available, 4 GiB swap and 0 B swap used (not peak telemetry) |
| Engine | llama.cpp b13368, commit 7b923e60a; CPU plugin libggml-cpu-alderlake.so |
| CUDA package | llama-b13368-bin-ubuntu-cuda-12.8-x64.tar.gz; matching cudart bundle; exact hashes must be reconciled with local manifest |
| CPU package | llama-b13368-bin-ubuntu-x64.tar.gz; 23.37 MiB; SHA-256 20bc773e5520fd593df1cd7f51d9845f4b7e565296fbda940db739727358ba83 verified by sha256sum |
| Model | Qwen3-4B-Q4_K_M.gguf; bench reported 4.02 B parameters, 2.32 GiB; exact model SHA-256/revision not present in this chat evidence |
| Storage | 3.6 GiB endpoint artifacts after CPU package; prior free-space snapshot 951 GiB guest; host backing-volume free space not sampled in this diagnostic |
| Power | Initial runs before controlled Performance preparation; subsequent instructions requested AC and OMEN Performance. Actual profile, thermal stabilization and per-run resource telemetry not independently recorded. |

Artifact paths below are relative to the research node's repository (no absolute username dependency).

## 3. Investigation and observed evidence

### 3.1 GPU feasibility (context, not part of WA-001 verification)

Host and guest NVIDIA-SMI both recognized the GPU; /dev/dxg and /usr/lib/wsl/lib/libcuda.so.1 were available. The first llama.cpp device-list query returned no devices. It subsequently returned CUDA0 (8123 MiB, 6999 MiB free) when the process library search path included its executable directory, matching CUDA 12.8 libraries and the WSL driver library directory. No driver change was needed. Exact cause of the earlier loader failure remains unconfirmed. See WA-002 in the register.

CUDA smoke test: pp128 = 975.78 tokens/s; tg32 = 78.11 tokens/s, 1 repetition, ngl=99. This proves synthetic inference executed on the CUDA backend, not full T03 acceptance or formal measured speedup. The CLI attempt with --no-conversation failed due to an unsupported argument; no inference occurred in that invocation.

### 3.2 CPU diagnosis and workaround verification

All values below are reported by llama-bench, not reconstructed from wall-clock duration. Diagnostic IDs are local to this problem, not replacements for EXP-001-Txx IDs. Every rate is from one sample (reported SD 0.00 does not establish repeatability). Timeout = 124 from GNU timeout; unreported values are not zero.

| Test | Runtime | ngl | Threads | poll | GOMP_SPINCOUNT | Workload | Result | Exit |
|---|---|---:|---:|---:|---|---|---|---|
| D01 | CUDA-capable | 0 | default 16 | default 50 | not overridden | pp128, tg32, r1 | pp 20.70; tg 0.07 t/s; backend column CUDA; CPU isolation not proven | completed; code not captured |
| D02 | CUDA-capable | 0 | 16 | 50 | not overridden | tg8, no warmup; nkvo=1, nopo=1 | timeout, 60 s | 124 |
| D03 | CUDA-capable | 0 | 16 | 50 | not overridden | as D02 plus dev=none | timeout, 60 s | 124 |
| D04 | CPU-only | 0 | 16 | 50 | not overridden | tg8, no warmup, dev=none, nkvo=1, nopo=1 | timeout, 60 s | 124 |
| D05 | CPU-only | 0 | 4 | 50 | not overridden | otherwise D04 | 13.68 t/s | 0 |
| D06 | CPU-only | 0 | 8 | 50 | not overridden | otherwise D04 | 0.18 t/s | 0 |
| D07 | CPU-only | 0 | 8 | 0 | not overridden | otherwise D04 | 0.16 t/s | 0 |
| D08 / V01 | CPU-only | 0 | 8 | 0 | 0 | otherwise D07 | 8.53 t/s | 0 |
| D09 / V02 | CPU-only | 0 | 16 | 0 | 0 | otherwise D08 except threads | 6.68 t/s | 0 |

D04 establishes that the CUDA-capable executable is not necessary for the anomaly. D05–D06 establish an observed thread-count sensitivity. D07 shows that disabling GGML polling alone did not recover performance. D07–D08 change GOMP_SPINCOUNT only in the supplied command and show a 53.31x observed rate increase. D09 confirms completion with 16 threads after the workaround, but comparing with D04 changes both poll and spin count; do not claim a 16-thread single-variable experiment or calculate a speedup against a timeout.

D01's 0.07 t/s corresponds approximately to 457 s for 32 generated tokens, not a separately measured wall-clock time. The D02–D04 timeouts are preserved as failures, not included as zero throughput. No hybrid performance or text correctness was measured.

### 3.3 Runtime diagnostics

- ldd CPU plugin resolves libgomp.so.1 to /lib/x86_64-linux-gnu/libgomp.so.1.
- OMP_DISPLAY_ENV=VERBOSE reports _OPENMP=201511; OMP_DYNAMIC=FALSE; OMP_NUM_THREADS=1 in the help process; OMP_PROC_BIND=FALSE; OMP_PLACES empty; OMP_WAIT_POLICY=PASSIVE; GOMP_SPINCOUNT=300000. Explicit -t values govern the benchmark requests; the help-process OMP_NUM_THREADS value is not proof of execution thread count.
- CPU affinity permits 0–15; guest reports 16 cores with one thread/core and full virtualization. Guest vCPU affinity is not evidence of host P-core pinning.
- Query /sys/fs/cgroup/cpu.max produced no output; CPU quota is unknown, not confirmed unlimited.
- Sample terminal results are copied into the evidence extract in evidence/EXP-001/PROB-001/; original complete stdout/stderr logs and exact per-run timestamps are not available in this documentation snapshot.

## 4. Primary-source research (reviewed 2026-12-20)

| Source | Relevant finding and limitation |
|---|---|
| [llama.cpp token-generation performance guide](https://github.com/ggml-org/llama.cpp/blob/master/docs/development/token_generation_performance_tips.md) | Excessive thread count can make decode very slow; explicitly recommends testing fewer threads. General guidance, not exact diagnosis. |
| [llama.cpp discussion #572](https://github.com/ggml-org/llama.cpp/discussions/572) | User reports describe P-core-only performance gains and synchronization imbalance on hybrid Intel CPUs. Different CPU and older builds. |
| [llama.cpp #31516](https://github.com/ggml-org/llama.cpp/issues/31516) | Open report of hybrid Intel decode regressions with GCC >=14 and libgomp's spin count set to 1; workarounds include forcing 300000 or disabling OpenMP. Our observed default was already 300000, and forcing 0 improved performance; do not conflate these issues or blindly apply the opposite remedy. |
| [llama.cpp #28625](https://github.com/ggml-org/llama.cpp/issues/28625) | Unconfirmed report of default thread-count detection on hybrid CPUs without SMT. Our test sets threads explicitly, so it is contextual rather than an established cause. |
| [Microsoft WSL discussion #9190](https://github.com/microsoft/WSL/discussions/9190) | Historical discussion of hybrid-core scheduling and vCPU vs physical core assignment; not confirmation of a present WSL bug. |
| [Intel 285H specifications](https://www.intel.com/content/www/us/en/products/sku/241747/intel-core-ultra-9-processor-285h-24m-cache-up-to-5-40-ghz/specifications.html) | Physical 6+8+2 core topology and 16 threads. |
| [GNU libgomp GOMP_SPINCOUNT documentation](https://gcc.gnu.org/onlinedocs/gcc-16.1.0/libgomp/GOMP_005fSPINCOUNT.html) | Controls duration of busy-waiting before passive waiting; supports 0. Actual loaded system GCC library version remains to be recorded. |
| [llama.cpp discussion #27111](https://github.com/ggml-org/llama.cpp/discussions/27111) | Another reported CPU/OpenMP regression associated with an older server-specific worker-path change; discussion identifies PR #27133 as fix. Not applicable by default to b13368 llama-bench. |

No exact upstream patch for MAXIOMEN/WSL2/b13368 was identified. A related report or patch is not proof of this problem's root cause.

## 5. Workaround and consequences

WA-001: set GOMP_SPINCOUNT=0 on the benchmark process, with the same pinned runtime/model. Keep --poll 0 in the verified profile; polling alone was ineffective. This changes GNU OpenMP waiting behavior and avoids persistent host, driver, kernel or package modification. See the standalone WA-001 procedure for complete commands, rollback and validation.

Tradeoffs: sleeping/waking can increase barrier latency in other environments and workloads; do not assume this setting universally improves speed. At 8 and 16 threads the workaround completed, but 4 threads with default spin count had a higher observed rate than either. Four threads under WA-001 have not been measured yet.

## 6. Follow-up tests and acceptance gates (proposed)

- V01/V02 functional mitigation: **PASS (observed single-run only)** — tg8 completes within 60 s and exit 0 at 8 and 16 threads, 8.53 and 6.68 t/s respectively. V01 has a matching command-level control D07.
- V03 repeated thread sweep: **PENDING** — t=1,2,4,6,8,12,16; tg8; three repetitions each; poll=0, spin count=0. User was given the command; no output supplied at documentation cutoff. Require completed samples and finite positive rates; select best measured candidate after inspecting variability. Diagnostic only.
- V04 repeated A/B at selected thread count and at 8/16: **PENDING** — hold all other settings, log GOMP_SPINCOUNT effective value, reverse/order balance, fixed power/thermal baseline; retain timeouts. Require repeatable successful mitigated runs, separately report unmitigated failure/slowdown; do not require a particular speedup or silently omit timeouts.
- V05 formal CPU baseline: **PENDING** — amend EXP-001 protocol's fixed 8 threads and waiting policy if the owner approves after sweep. Use same pinned CUDA-capable runtime across modes per protocol unless approved amendment; validate WA-001 on that binary independently. Run full pp512/tg128, service validation, required repetitions and telemetry per approved protocol. Compare variability using existing <=10% CV gate.
- V06 native Windows control / alternative no-OpenMP build: **PENDING** if root-cause isolation is still warranted. Same model and comparable build, record build/toolchain differences; not native Linux parity, not proof of WSL defect in isolation.
- V07 GPU/hybrid regression check: **PENDING** — re-run CUDA and initial hybrid (18 GPU layers) under controlled configurations; record placement, timings, resources and correctness. Do not assume a CPU workaround is required for CUDA.

## 7. Conclusion and limits

Reusing the pinned CPU runtime and configuring process-scoped waiting behavior restored functional inference at 8 and 16 threads. Evidence implicates waiting/synchronization behavior in this environment but cannot identify whether underlying scheduling, CPU topology, libgomp or ggml implementation is the primary defect. No permanent configuration or source-code patch was applied. Keep the problem open; formal EXP-001 remains incomplete. Do not report diagnostic speedups as general CPU/GPU comparisons or architecture superiority.

**Design implication (hypothesis):** future hardware-aware scheduling should evaluate workload-specific thread count, affinity and waiting policy as measured capability-profile parameters rather than maximize core count. No scheduler implementation or permanent architecture decision is yet authorized.

## 0.1.5-draft evidence update (COMM-001)

The controlled V04 A/B diagnostic (three invocations per setting, fixed poll=0, CPU-only b13368, tg8, no warmup, 60 s cutoff) met its candidate mitigation gate at eight and sixteen threads. Eight-thread medians: 0.1685 vs 8.0268 t/s (47.628x); sixteen-thread controls timed out 3/3, treatment completed 3/3 (median 5.4767 t/s). Four-thread spin-zero median 9.1395 t/s was the highest measured cell median. The separate broader V03 sweep and formal EXP-001 acceptance remain pending; no universal scaling, confirmed mechanism or permanent policy claim. Evidence was reprocessed after a runner schema error (PROB-002); all original and derived checksums passed per operator. Raw evidence is retained on MAXIOMEN; this archive contains a transcription only.

## 0.1.6 checkpoint — 2026-12-21

45/45 synthetic samples, nine measured service blocks and 63/63 valid service requests collected; actual CPU/GPU/hybrid placement checks passed. Hybrid pp512 CV 10.69% exceeds the independent pp/tg threshold; shared-memory attribution remains OPEN. Operator verified 18 directory ledgers. See EXP-001_Results_20261221.md for the complete gate overlay, resource measurements, failures, and evidence limitations. No formal acceptance, final stack, universal tuning rule or cross-node inference claim. Earlier status text is historical and superseded by this checkpoint for current progress.
