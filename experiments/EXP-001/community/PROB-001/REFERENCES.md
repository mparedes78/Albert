# Prior reports and documented techniques

Reviewed 2026-12-20. The following precedents establish that both thread-count sensitivity and GNU OpenMP waiting policy are known. They do not establish the root cause on MAXIOMEN.

| Source | Prior observation | Relevance / distinction |
|---|---|---|
| [GNU libgomp: GOMP_SPINCOUNT](https://gcc.gnu.org/onlinedocs/gcc-15.1.0/libgomp/GOMP_005fSPINCOUNT.html) and [March 2013 documentation patch](https://gcc.gnu.org/legacy-ml/gcc-patches/2013-03/msg00688.html) | Existing knob controls active wait before passive waiting; zero is supported. | No novel feature or technique claimed. |
| [ggml-org/llama.cpp discussion #572](https://github.com/ggml-org/llama.cpp/discussions/572) | Hybrid P/E core thread scaling complaints. | Historical hardware/scheduling context; not this build. |
| [ollama/ollama #17916](https://github.com/ollama/ollama/issues/17916) (2026-08-21) | AMD EPYC container with 4-CPU allowance: 8 threads 0.27 t/s versus 4 threads 12.07 t/s; throttling recorded. | Similar severe loss, but container quota was demonstrated in that case; ours is WSL2 x86 hybrid and effective quota has not been established. |
| [ggml-org/llama.cpp #30070](https://github.com/ggml-org/llama.cpp/issues/30070) (2026-10-06) | Default thread detection ignoring cgroup v2 CPU limits. | Our benchmark uses explicit thread count, not automatic detection. Related mechanism worth investigating, not proof of duplication. |
| [Raspberry Pi 5 llama.cpp deployment](https://ljvmiranda921.github.io/notebook/2026/09/27/llm-raspberry-pi/) (2026-09-27) | Uses GOMP_SPINCOUNT=0 in llama.cpp launch configuration. | Existing applied technique; ARM/BLIS workload and no isolated A/B improvement reported. |
| [ggml-org/llama.cpp #31516](https://github.com/ggml-org/llama.cpp/issues/31516) (2026-11-01) | Reported slow decode on hybrid Intel/GCC >=14 due to low spin count; increasing to 300000 helped in that environment. | Opposite observed direction from our case; cite as prior art on waiting policy and environment-dependent behavior, not the same defect. |
| [Habr: llama.cpp, PyTorch and ONNX Runtime with Docker --cpus 2](https://habr.com/ru/articles/1120636/) (2026-12-16) | Reported llama-bench Qwen3-1.7B Q4_0 on Xeon Gold 5412U, 24 threads under a 2-CPU quota; 6.33 to 10.19 t/s with GOMP_SPINCOUNT=0. | Closest published workaround measurement found. Different workload, physical CPU, runtime/build and virtualized/container constraint. |
| [Microsoft WSL discussion #9190](https://github.com/microsoft/WSL/discussions/9190) | Discussion of hybrid CPU scheduling and vCPU vs physical CPU mapping. | Context only; not a confirmed current WSL defect. |
| [Intel Core Ultra 9 285H specifications](https://www.intel.com/content/www/us/en/products/sku/241747/intel-core-ultra-9-processor-285h-24m-cache-up-to-5-40-ghz/specifications.html) | 6 P-cores, 8 E-cores, 2 low-power E-cores, 16 total threads. | Physical hardware topology; WSL guest reporting 16 CPUs does not establish physical core placement. |
| [llama-bench documentation](https://github.com/ggml-org/llama.cpp/tree/master/tools/llama-bench) | Benchmark parameters and output formats. | Use help of exact installed build as authority. |

No exact prior report was located in the searched public material for the combined MAXIOMEN-like 285H + WSL2 + b13368 + Qwen3-4B configuration. Search coverage is not exhaustive; absence of a match is not evidence of novelty. Link relevant issues or use the repository's Discussions section; avoid opening a duplicate new-bug claim.
