# Additional infrastructure case: severe multithreaded CPU decode slowdown under WSL2 (Intel Core Ultra 9 285H)

> DRAFT — preliminary observation, awaiting repeated A/B results. This is a supplementary report of a known class of CPU thread-count / synchronization problems on different infrastructure. Not a claim of a newly discovered bug, a new workaround, a patch or confirmed identical root cause. Intended for a related discussion/issue comment or maintainer-recommended venue, not a duplicate new bug report.

## Context

While evaluating local heterogeneous inference in AlbertIQ Research, we observed an unexpectedly extreme slowdown in CPU-only llama.cpp inference when increasing the requested thread count on a hybrid Intel mobile CPU under WSL2.

The earlier CUDA-enabled build detected the GPU and completed synthetic inference after an explicit library path was supplied. The CPU slowdown persisted with the separate CPU-only package and accelerator use disabled. In one controlled-command comparison, setting GNU OpenMP's spin count to zero restored much of the throughput. We are reporting an additional configuration where an existing technique appears useful; we do not claim it was invented here or assume that this is the same cause as any existing issue.

## Environment (initial diagnostic)

- Physical CPU: Intel Core Ultra 9 285H, 6 P / 8 E / 2 LP-E cores, 16 threads; guest exposes 16 allowed vCPUs, no verified host P/E mapping.
- Host: Windows 11 Home, WSL2 Ubuntu 24.04 LTS, previously reported kernel 6.6.114.1-microsoft-standard-WSL2; effective versions to be captured by the repeated test.
- 32 GiB physical RAM; guest snapshot 15 GiB total, 14 GiB available, 4 GiB swap with no use at snapshot.
- Host GPU: RTX 5070 Laptop 8 GB (not used in the controlled CPU run).
- llama.cpp build b13368, commit 7b923e60a, official Ubuntu x64 CPU package; CPU plugin libggml-cpu-alderlake.so; linked GNU libgomp system library. CPU package SHA-256 verified: 20bc773e5520fd593df1cd7f51d9845f4b7e565296fbda940db739727358ba83.
- Qwen3-4B Q4_K_M GGUF (4.02B parameters, 2.32 GiB in bench output). Model SHA-256 pending repeated-run manifest.
- OMP_DISPLAY_ENV in a prior help process: OMP_WAIT_POLICY=PASSIVE, GOMP_SPINCOUNT=300000, _OPENMP=201511.
- Effective cgroup quota unknown (previous cpu.max query returned no text). AC/power/thermal state not consistently logged in preliminary trials.

## Preliminary observations — single measured repetition each

Synthetic workload, 8 generated tokens, no warmup, CPU package, --dev none, -ngl 0, -nkvo 1, -nopo 1.

| Threads | poll | GOMP_SPINCOUNT | tg8 (tokens/s) | Status |
|---:|---:|---|---:|---|
| 4 | 50 (default) | inherited | 13.68 | completed |
| 8 | 50 (default) | inherited | 0.18 | completed |
| 8 | 0 | inherited | 0.16 | completed |
| 8 | 0 | 0 | 8.53 | completed |
| 16 | 50 (default) | inherited | N/A | timeout (60 s) |
| 16 | 0 | 0 | 6.68 | completed |

At 8 threads the two poll=0 runs differed in the supplied command only by the spin-count environment assignment (53.31x observed improvement in one comparison). For 16 threads the initial comparison also changes polling, so it is not a clean isolated A/B. The 4-thread measurement is a different configuration, not a comparison against the same 8-thread workload configuration. No percentages for timeout cases. These are exploratory results, not a generalized speedup claim.

## Minimal reproduction on this infrastructure

Use matching prebuilt CPU-only runtime and the same GGUF; set the model path relative to the current directory or use your local path. Example assumes the model file is in the current directory; adjust only this path and run from the directory containing llama-bench and its shared libraries.

Control (A; explicitly reproduces the previously observed default):

```bash
GOMP_SPINCOUNT=300000 OMP_DISPLAY_ENV=VERBOSE LD_LIBRARY_PATH="$PWD" \
timeout 60s ./llama-bench -m ./Qwen3-4B-Q4_K_M.gguf \
  -dev none -ngl 0 -nkvo 1 -nopo 1 -t 8 --poll 0 \
  -p 0 -n 8 -r 1 --no-warmup -o jsonl --progress
```

Treatment B (same command, only spin count changed):

```bash
GOMP_SPINCOUNT=0 OMP_DISPLAY_ENV=VERBOSE LD_LIBRARY_PATH="$PWD" \
timeout 60s ./llama-bench -m ./Qwen3-4B-Q4_K_M.gguf \
  -dev none -ngl 0 -nkvo 1 -nopo 1 -t 8 --poll 0 \
  -p 0 -n 8 -r 1 --no-warmup -o jsonl --progress
```

Expected: valid CPU-only decoding should complete within the diagnostic timeout; investigate if increasing threads causes severe slowdown. Observed: preliminary mitigation above. No source patch is necessary to test the existing spin-count setting.

## Controlled repeat results

**PENDING — do not publish as completed.** Insert reviewed PUBLIC_RESULTS.md after running the 18-case test matrix: 4, 8, 16 threads x 2 spin settings x 3 independent process trials, all with poll=0. Include individual rates/timings and censored timeouts, exact runtime/toolchain and model identity, resource/scheduling context, and per-condition counts/median/sample SD. Attach sanitized evidence, not local absolute paths.

## Relationship to prior reports

- [llama.cpp #30070](https://github.com/ggml-org/llama.cpp/issues/30070) and [Ollama #17916](https://github.com/ollama/ollama/issues/17916): prior thread-count / CPU quota sensitivity and severe slowdown. Our CPU counts are explicit and we have not yet established an effective cgroup limit.
- [llama.cpp #31516](https://github.com/ggml-org/llama.cpp/issues/31516): OpenMP waiting policy on Intel hybrid CPUs; the helpful adjustment there was in the opposite direction. Our evidence is different rather than a proposed correction to that report.
- [llama.cpp discussion #572](https://github.com/ggml-org/llama.cpp/discussions/572): prior hybrid-core performance discussion.
- [Habr, Dec 16, 2026](https://habr.com/ru/articles/1120636/): prior direct use of GOMP_SPINCOUNT=0 in llama-bench, 6.33 to 10.19 t/s under a Docker 2-CPU quota. This setting is already documented and used elsewhere.
- [GNU libgomp documentation](https://gcc.gnu.org/onlinedocs/gcc-15.1.0/libgomp/GOMP_005fSPINCOUNT.html): existing waiting-policy knob.
- [Microsoft WSL discussion #9190](https://github.com/microsoft/WSL/discussions/9190): virtualization/hybrid topology context, not proof of our cause.

Additional precedents are listed in REFERENCES.md.

## Questions for maintainers

1. Does this additional case fit an existing issue or discussion, and which thread would be the right place to contribute the data?
2. Would a captured effective CPU quota and scheduler/throttling counters, or a same-model native Windows / no-OpenMP build comparison, help distinguish this case?
3. Should the runtime documentation caution that waiting-policy tuning is workload and environment dependent, with examples requiring controlled measurements rather than an unconditional default?

Thanks for the prior research and the open-source tools. This evidence is from AlbertIQ Research's MAXIOMEN lab, offered as a reproducible observation, not a new-bug assertion.
