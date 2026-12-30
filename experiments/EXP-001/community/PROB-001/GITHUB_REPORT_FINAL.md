# Supplementary reproduction: extreme CPU decode slowdown on Core Ultra 9 285H under WSL2

**AlbertIQ Research | 2026-12-20 | llama.cpp b13368 (7b923e60a)**

> This is a supplementary reproduction of a previously reported class of CPU thread-scaling and synchronization problems in a different environment. It is not a claim of a new bug, a novel workaround, a source-code fix, or a confirmed identical root cause. We would like to contribute the measurements to the relevant existing discussion or issue, subject to maintainer guidance.

## TL;DR

With the official CPU-only llama.cpp b13368 build, Qwen3-4B Q4_K_M and fixed GGML polling, we observed an extreme decode slowdown with eight and sixteen threads under WSL2 on an Intel Core Ultra 9 285H. A process-local **GOMP_SPINCOUNT=0** setting, compared with the previously observed default of 300000, improved median tg8 throughput at eight threads from **0.1685 to 8.0268 tokens/s (47.628x)**. At sixteen threads, all three controls hit the 60-second cutoff while all three treatment runs completed (median 5.4767 t/s). This is a small diagnostic experiment, not a general performance claim.

## Environment

- Intel Core Ultra 9 285H (6 P, 8 E, 2 LP-E; 16 total cores/threads), HP OMEN laptop; 32 GiB host RAM; Windows 11 Home.
- Ubuntu 24.04 LTS on WSL2; guest kernel 6.6.114.1-microsoft-standard-WSL2; 16 visible logical CPUs and affinity permits all 16.
- Observed guest cgroup values: cpu.max=max 100000; cpuset.cpus.effective=0-15. The queried scope showed no explicit CPU bandwidth ceiling. Effective ancestor limits and physical host core placement have not been established.
- Official Ubuntu x64 CPU package, b13368 / 7b923e60a; GGML CPU plugin libggml-cpu-alderlake.so, system GNU libgomp 14.2.0-4ubuntu2~24.04.2. Earlier help process displayed OMP_WAIT_POLICY=PASSIVE and GOMP_SPINCOUNT=300000.
- Qwen3-4B-Q4_K_M GGUF, 2,491,323,904 bytes, 4,022,468,096 parameters; CPU-only, devices=none, zero GPU layers, KV/no-op offload disabled. RTX 5070 Laptop GPU present in host, not used by this benchmark.
- AC and OMEN Performance, host reserves and competing workload closure operator-confirmed; no independently sampled host temperature, clocks or power. Guest guards were active; resource/telemetry logs retained locally.

Artifact identities:

- model_sha256: `7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5`
- cpu_archive_sha256: `20bc773e5520fd593df1cd7f51d9845f4b7e565296fbda940db739727358ba83`
- bench_sha256: `f181340cd1623bce3735073c42fc56eb025e15780cd0e4db721a4596c6dd907f`
- cpu_plugin_sha256: `e11749d92e874070a0c894d0eac27cb0a24aaba79e844606fe369d9119b32a34`
- libgomp_sha256: `9764c1d108d206ca681320d9111fbba20797e85e021198354dbc75a256dd1402`

## Reproduction

Use the pinned CPU package and matching GGUF locally. Run from the runtime directory, set MODEL to the actual GGUF filename/path, and repeat sequentially. Below, the two variants differ only in the process-scoped GNU OpenMP spin count. Substitute 4 or 16 for the thread count to reproduce the other cells. No persistent environment, driver, kernel or source-code change is required.

```bash
# Control A
GOMP_SPINCOUNT=300000 OMP_DISPLAY_ENV=VERBOSE LD_LIBRARY_PATH="$PWD" \
timeout 60s ./llama-bench -m "$MODEL" \
  -dev none -ngl 0 -nkvo 1 -nopo 1 -t 8 --poll 0 \
  -p 0 -n 8 -r 1 --no-warmup -o jsonl --progress

# Treatment B
GOMP_SPINCOUNT=0 OMP_DISPLAY_ENV=VERBOSE LD_LIBRARY_PATH="$PWD" \
timeout 60s ./llama-bench -m "$MODEL" \
  -dev none -ngl 0 -nkvo 1 -nopo 1 -t 8 --poll 0 \
  -p 0 -n 8 -r 1 --no-warmup -o jsonl --progress
```

The actual harness imposed 60 s by monotonic timer and process termination, recording a conventional timeout status 124, rather than relying on shell timeout. Each sample was one fresh process, tg8, no warmup, one repetition, poll=0. The matrix was 4/8/16 threads x two spin counts x three processes; thread order rotated and within-thread A/B order alternated. All other command arguments were held fixed. We retained timeouts as censored observations, not zero rates. Wall process time includes initialization; t/s is llama-bench's measured decode rate.

## Results

| Threads | Spin count | Completed | Timeouts | Mean t/s | Median t/s | Sample SD |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 300000 | 3/3 | 0 | 8.9503 | 7.8048 | 2.6282 |
| 4 | 0 | 3/3 | 0 | 9.2236 | 9.1395 | 0.3844 |
| 8 | 300000 | 3/3 | 0 | 0.1612 | 0.1685 | 0.0133 |
| 8 | 0 | 3/3 | 0 | 7.8091 | 8.0268 | 0.7592 |
| 16 | 300000 | 0/3 | 3 | N/A | N/A | N/A |
| 16 | 0 | 3/3 | 0 | 5.4000 | 5.4767 | 0.4867 |

| Case | Threads | Spin count | Status | Exit | t/s | Process elapsed (s) |
|---|---:|---:|---|---:|---:|---:|
| R1-T04-S300000 | 4 | 300000 | VALID | 0 | 7.804768 | 2.606 |
| R1-T04-S0 | 4 | 0 | VALID | 0 | 9.139476 | 2.206 |
| R1-T08-S0 | 8 | 0 | VALID | 0 | 8.026762 | 2.306 |
| R1-T08-S300000 | 8 | 300000 | VALID | 0 | 0.168530 | 47.494 |
| R1-T16-S300000 | 16 | 300000 | TIMEOUT | 124 | N/A | 60.132 |
| R1-T16-S0 | 16 | 0 | VALID | 0 | 4.879456 | 3.212 |
| R2-T08-S300000 | 8 | 300000 | VALID | 0 | 0.145901 | 55.052 |
| R2-T08-S0 | 8 | 0 | VALID | 0 | 6.964874 | 2.507 |
| R2-T16-S0 | 16 | 0 | VALID | 0 | 5.476718 | 3.010 |
| R2-T16-S300000 | 16 | 300000 | TIMEOUT | 124 | N/A | 60.143 |
| R2-T04-S0 | 4 | 0 | VALID | 0 | 8.888186 | 2.306 |
| R2-T04-S300000 | 4 | 300000 | VALID | 0 | 7.089384 | 2.610 |
| R3-T16-S300000 | 16 | 300000 | TIMEOUT | 124 | N/A | 60.092 |
| R3-T16-S0 | 16 | 0 | VALID | 0 | 5.843841 | 2.719 |
| R3-T04-S300000 | 4 | 300000 | VALID | 0 | 11.956822 | 2.106 |
| R3-T04-S0 | 4 | 0 | VALID | 0 | 9.643105 | 2.507 |
| R3-T08-S0 | 8 | 0 | VALID | 0 | 8.435668 | 2.307 |
| R3-T08-S300000 | 8 | 300000 | VALID | 0 | 0.169215 | 47.932 |

- At 4 threads: median treatment/control = 1.171x. The control SD is high; this small sample does not establish a robust improvement.
- At 8 threads: median treatment/control = 47.628x. All 3/3 runs completed under each setting.
- At 16 threads: treatment completed 3/3; control timed out 3/3. No numeric throughput ratio is assigned.
- Four threads with spin count zero had the highest observed median in the tested cells; this is not an optimal-thread-count claim beyond this workload.

The predeclared diagnostic gate was met at eight and sixteen threads. This is not the formal EXP-001 baseline; no text-correctness, GPU/hybrid performance, energy, long-context, statistical significance or root-cause conclusion is asserted.

## Evidence integrity and an automation correction

Run ID: 20261220T215158591697Z. The first parser expected the singular JSON field backend, whereas the actual b13368 output uses backends. Fifteen completed invocations were initially labeled INVALID despite exit code 0. The raw JSONL records and OpenMP diagnostic logs were retained. We corrected only the schema lookup (accept backends, fallback to backend), revalidated the recorded effective spin count, build, CPU backend, workload and rate offline, and recovered all 15 completed invocations. No additional benchmark was launched to obtain these numbers; the three timeout outcomes were unchanged. The original script identity was checked against its manifest during reprocessing. The operator ran sha256sum --check --quiet SHA256SUMS on both original and derived evidence directories and reported PASS. The private raw data remains on the research node; this report is based on the operator-supplied results and integrity-check transcript, not an independent remote audit. A sanitized per-run extract can be provided if requested.

## Related reports and known technique

- [llama.cpp discussion #572](https://github.com/ggml-org/llama.cpp/discussions/572) — prior hybrid Intel core/thread scaling concerns.
- [Ollama #17916](https://github.com/ollama/ollama/issues/17916) — severe throughput collapse with excessive threads in a CPU-limited container.
- [llama.cpp #30070](https://github.com/ggml-org/llama.cpp/issues/30070) — CPU quota-aware default thread count; our tests set thread count explicitly.
- [llama.cpp #31516](https://github.com/ggml-org/llama.cpp/issues/31516) — hybrid Intel/OpenMP performance sensitivity; the helpful spin-count adjustment in that reported environment was in the opposite direction.
- [Prior llama-bench A/B under Docker, Dec 16, 2026](https://habr.com/ru/articles/1120636/) — GOMP_SPINCOUNT=0 was already applied to inference on CPU-quota-limited Xeon infrastructure; reported 6.33 to 10.19 t/s. Our case is different hardware, virtualized environment, model and build.
- [GNU libgomp documentation](https://gcc.gnu.org/onlinedocs/gcc-15.1.0/libgomp/GOMP_005fSPINCOUNT.html) — spin count is an established waiting-policy control.
- [Microsoft WSL discussion #9190](https://github.com/microsoft/WSL/discussions/9190) — context for hybrid CPU scheduling and vCPU assignment.

These links establish precedent, not equivalence of cause. We did not find an exact match in the material searched for this combined hardware/WSL/build configuration; search coverage is incomplete. Do not interpret that as proof of novelty.

## Questions for maintainers

Would this additional reproduction be useful in an existing issue/discussion, and which thread is most appropriate? Would inspecting CPU quota ancestry and scheduling counters, comparing a native Windows CPU build, or a controlled no-OpenMP build help isolate this case? A possible documentation addition is to describe waiting-policy tuning as environment- and workload-dependent, not a universal default recommendation.

Thank you for the existing research and the open-source runtime. We are contributing reproducible diagnostic evidence, not proposing a new defect classification or patch.
