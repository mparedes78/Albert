# EXP-001 — Local heterogeneous inference baseline

**Protocol:** 0.1.0-draft | **Date:** 2026-12-20 | **Node:** MAXIOMEN (Research Node 001)  
**Status:** PROPOSED — owner approval required; no execution authorized.  
**Dependencies:** AlbertIQ Research v0.1.2-draft (EXECUTION_PLAN, RESOURCE_BUDGETS, HARDWARE_BASELINE, EXPERIMENT_TEMPLATE); RES-001.01 and RES-001.03.  
**POC:** POC-001. This protocol supersedes no approved baseline document.

## 1. Research question and hypothesis

Can one pinned llama.cpp CUDA-capable runtime run the same Qwen3-4B Q4_K_M GGUF workload reproducibly on CPU-only, GPU-accelerated and partial-offload configurations within MAXIOMEN's existing physical resources? H1: all three placements can meet the correctness, placement and budget gates below. A failure to meet them falsifies H1 for the affected configuration; it does not demonstrate universal infeasibility. No relative speedup is assumed.

The output is a reference for subsequent placement, scheduling and distributed experiments. No distributed performance, physical fault tolerance, native Linux parity, or permanent stack selection is claimed.

## 2. Prerequisites and inventory (EXP-001-T01)

Historical baseline (not current measurements):

| Component | Reported inventory |
|---|---|
| Host | HP OMEN Slim 16-an0xxx / MAXIOMEN |
| CPU | Intel Core Ultra 9 285H; 16 cores / 16 logical processors |
| GPU | RTX 5070 Laptop; 8151 MiB dedicated VRAM; 6415 MiB free in historical sample |
| RAM | 32 GiB DDR5-5600; 2 x 16 GiB |
| Storage | 1 TB NVMe; actual free space unknown |
| OS | Windows 11 Home build 26300, WDDM; driver 621.40 historically |
| Virtualization | WSL2 available; only stopped docker-desktop observed; independent distro unverified |

**After approval only:** collect read-only host/guest inventory and save raw output with UTC timestamp and exit status. Proposed Windows commands: `Get-CimInstance Win32_OperatingSystem`, `Get-CimInstance Win32_Processor`, `Get-CimInstance Win32_PhysicalMemory`, `Get-PhysicalDisk`, `Get-Volume`, `powercfg /GETACTIVESCHEME`, `wsl --version`, `wsl --status`, `wsl --list --verbose`, `nvidia-smi`, `nvidia-smi -q`. Redact serial numbers, usernames and unrelated paths before sharing. Record AC/battery state and OEM power profile manually.

In an already available independent WSL2 Linux distro: `cat /etc/os-release`, `uname -a`, `lscpu`, `free -m`, `cat /proc/meminfo`, `cat /proc/swaps`, `df -h`, `nvidia-smi` (if available). Record effective memory/swap cap, GPU device and compute capability, CUDA runtime/device availability and any unsupported queries. Record storage backing-volume free space on Windows and guest free space; they are not additive. Do not use docker-desktop as the research distribution. Do not start a missing distro, install, edit .wslconfig, drivers, or power limits at this stage.

**Artifact freeze gate:** prefer Ubuntu 24.04 LTS in independent WSL2 and compatible prebuilt llama.cpp CUDA binaries. Confirm CUDA architecture support for the actual GPU (Blackwell CC 12.0 expected per RES-001.03, CUDA >=12.8 when applicable). Do not install Linux NVIDIA kernel drivers inside WSL. Pin exact distro/build, Windows driver, CUDA runtime, llama.cpp tag/commit, release URL, binary and dependency SHA-256, Qwen/Qwen3-4B-GGUF revision, Q4_K_M filename and SHA-256, license notices, template and tokenizer. Save version/help output, exact command lines and config flags. No latest tags. Until these values are verified, the manifest is NOT frozen and runs are blocked. If no compatible prebuilt package exists, propose a separately approved build; if guest lacks sufficient visibility, stop and propose alternatives. A small successful CUDA inference with placement logs is required before claiming compatibility; driver presence alone is insufficient.

## 3. Proposed architecture and controlled configuration

One physical host; one Linux WSL2 guest; one process/request at a time; loopback-only server if needed. Reuse llama-bench for synthetic measurement, llama-server or CLI for bounded prompt validation. Use the same CUDA-capable build, with CPU backend explicitly selected for T02. Windows Ollama is an optional later reference, not part of controlled comparison.

| Variable | Fixed proposed value |
|---|---|
| Model | Official Qwen3-4B GGUF Q4_K_M; exact revision/hash pending freeze |
| Context | 2048 tokens for prompt validation; synthetic benchmark context/occupancy recorded, same across modes |
| Precision | FP16 K and V cache; identical cache policy where possible |
| CPU threads | 8 generation and 8 batch threads; affinity default; record effective settings |
| Batch / microbatch | 512 / 128 tokens where supported |
| Concurrency | 1 sequence, no simultaneous models; no speculative decoding |
| Prompt processing | 512 tokens (pp512); generation 128 tokens (tg128); combined pg512,128 if supported |
| Text generation | Greedy (temperature 0), seed 42 where supported; max 32 generated tokens; non-thinking template mode; no tools |
| Accelerators | Flash attention off, if supported uniformly; log any unsupported option |
| File/cache policy | Same model file on Linux filesystem; mmap setting identical; no deliberate OS cache flush |
| Placement CPU | 0 GPU layers, disable accelerator device and GPU KV/compute; verify actual CPU execution |
| Placement GPU | Request all supported layers including output where applicable; verify actual offloaded layers and tensor/KV locations |
| Placement hybrid | Request 18 GPU transformer layers initially; verify actual counts/locations; remaining layers on CPU |

Resolve exact flag names against the pinned build documentation and help before execution. Freeze all effective settings in manifest. If a parameter cannot be held constant, document the difference and approve an amended protocol; do not silently alter comparisons. GPU-accelerated does not imply zero CPU/RAM work. The GGUF file is shared across modes; no second model or alternative quantization without owner approval.

## 4. Resource envelope (EXP-001-T06)

Estimates, not measured consumption: Q4_K_M file ~2384 MiB; FP16 KV theoretical payload at 2048 context = 2 × 36 × 8 × 128 × 2048 × 2 bytes = 288 MiB. Reference total ~2672 MiB excludes allocations, compute buffers, CUDA contexts and host copies. Actual usage must be measured.

| Resource | Preflight / operational limit |
|---|---|
| Dedicated VRAM | At least 1024 MiB host-wide free throughout. Incremental experimental use <= min(5120 MiB, initial free VRAM - 1024 MiB). Based on host-wide baseline delta, not per-process attribution. |
| Windows RAM | At least 4096 MiB available throughout |
| Linux RAM | At least 2048 MiB MemAvailable; respect effective WSL cap; no experiment-driven active swap growth |
| Disk | >=15 GiB free on host backing volume and guest before staging; after staging >=10 GiB host and guest free; <=5 GiB model/tool artifacts combined, <=250 MiB experiment evidence; reassess before download if estimates exceed limits |
| Runtime | One invocation/request at a time; 180 s/request, 600 s/benchmark invocation, maximum 120 min active benchmark session; stop and record a timeout |
| Thermals / power | Fixed normal AC profile, no overclock or power-limit changes. Pause on vendor/OS thermal warnings, thermal throttling sustained >=10 s, abnormal instability or power loss; do not resume until conditions normalize and owner authorizes. |

Poll host nvidia-smi (dedicated usage/free, utilization, temperature, power, clocks, throttling if available), Windows available physical memory/paging, guest MemAvailable/swap and process RSS at 1 s interval. Record per-mode idle memory for at least 10 s before launching. A single reserve breach, OOM, unexpected placement or shared GPU memory growth attributable to experiment triggers immediate controlled test termination; stop on sustained active paging (>=10 s with new experiment-driven swap/paging and falling memory reserve). Sampling may miss transient peaks; allocation logs complement samples. If critical host VRAM/RAM or guest RAM monitoring is unavailable, do not run GPU/hybrid or other affected mode. Thermal/power query gaps are recorded, not fabricated; do not continue if safe operation cannot be established. No GPU tuning or purchases.

## 5. Automated procedure and tests

Implementation of automation is deferred until approval. Plan: read-only inventory collector and manifest, existing benchmark JSON output, existing local CLI/server, standard shell/PowerShell orchestration plus a minimal validator only if needed. No custom inference or scheduler. Separate setup from execution; archive logs and exit codes. No arbitrary code from model output is executed.

Run on AC with documented power setting, close games and competing inference workloads with owner consent, record background GPU usage. Use fixed CPU -> GPU -> hybrid cold ordering in first round, then GPU -> hybrid -> CPU, then hybrid -> CPU -> GPU; balance warm blocks in the same rotation. A mode starts after prior process exits, resources are released and thermal/idle state is comparable (record baseline; wait up to 120 s for temperature within 5 °C of initial observed idle when available). If not comparable, pause/mark confounder. Do not clear host caches or reboot to simulate disk-cold conditions.

| ID | Automated check and acceptance criterion |
|---|---|
| T01 | Inventory manifest complete; immutable artifact hashes match; CPU backend available; CUDA placement/compute proven by approved smoke test, compatible flags and limits verified. If blocked, stop before affected mode. |
| T02 | CPU-only configuration; logs confirm 0 GPU offloaded layers and no GPU computation/KV placement; all applicable T05–T07 criteria met. Host GPU background use is not evidence of CPU test offload. |
| T03 | GPU-accelerated configuration; logs confirm all eligible model layers on the intended CUDA device and no silent CPU-layer fallback; actual exceptions (e.g. host-side operations) recorded; all applicable T05–T07 criteria met. |
| T04 | Hybrid configuration; logs confirm requested 18 GPU transformer layers and remaining CPU layers, with actual KV and tensor placement recorded; all applicable T05–T07 criteria met. |
| T05 | Per mode: 3 process-cold service loads, each followed by one fixed warm-up request and repeated warm requests as below; 5 measured warm samples per pp512, tg128 and combined pg512,128 if supported. All planned mandatory samples complete with valid timing/token counts. For independent pp/tg throughput, sample coefficient of variation (SD/mean) <=10% per mode/phase; if greater, mark INCONCLUSIVE, preserve data, investigate and seek approval for rerun. No minimum speedup. |
| T06 | No reserve breach, OOM, timeout, unexplained process failure or confounded placement; required telemetry samples and logs present for each run. Peak sampled resource usage within limits; report telemetry coverage and any optional gaps. |
| T07 | Every fixed prompt passes exact normalizer/expected answer check for each mode across warm validation repetitions; raw text, token counts, evidence hashes and manifest retained. No byte-for-byte cross-backend equality required for other generated text; correctness failures remain failures. |

**Synthetic workload:** llama-bench executes independent pp (512 tokens) and tg (128 tokens), and optional combined pg (512+128, labeled combined, not a substitute for pp/tg). Use 1 non-measured warm-up per measurement block when supported. Five samples per workload/mode, assigned across three blocks (2+2+1) with balanced order; if the upstream tool provides a separate warm-up setting use it, otherwise run a separately logged excluded invocation and record that its process does not warm the subsequent runtime. Preserve per-sample raw timings and workload identity. Do not treat artificial token benchmark as a text correctness test.

**Service workload:** three process-cold launches per mode (new process, no intentional OS filesystem cache reset), time from launch to ready; immediately issue first request to measure process-cold first response. Warm up once with a fixed excluded request after the first request; run five measured repetitions of each of the three fixed prompts across the three blocks (2+2+1, 15 warm validated responses per mode). First request and warm-up use P01; record their outputs and cold timings separately. Reset conversation/context and disable prompt cache reuse between requests if supported, keep loaded model resident. Fixed corpus (UTF-8, newline LF; request template and actual token counts in manifest):

| Prompt ID | Exact text | Expected normalized output |
|---|---|---|
| P01 | Reply with only the integer result of 17 + 25. | 42 |
| P02 | Reply with only the uppercase three-letter word CAT. | CAT |
| P03 | Return only the JSON object with key "status" and string value "ok". | {"status":"ok"} |

Normalize P01/P02 by trimming leading/trailing whitespace only, compare case-sensitively. P03: parse raw trimmed output as JSON, reject fences, prose, duplicate keys and extra keys; require exactly one property status with string value ok. No output repair, hidden reasoning stripping or manual correction; select and pin the official non-thinking template mode before running. Require 15/15 warm responses per mode and 3/3 first responses; validate warm-up separately as diagnostic. Greedy sampling still permits numerical differences; report them. No pass by merely producing plausible text. These minimal cases validate basic inference and output contract, not broad model quality.

## 6. Metrics and raw evidence

Capture run ID, mode, UTC start/end, elapsed monotonic time, model/runtime hashes, settings, exit status, placement logs, phase token counts, timings and monitor timestamps. Report:

- Synthetic prefill (input tokens/s), decode (output tokens/s), combined throughput labeled mixed; per phase n, mean, median, SD, CV, min/max; no p95 from five samples.
- Service load time (process start to ready); TTFT (request dispatch to first nonempty output-token event, not an HTTP header or reasoning metadata); end-to-end to final response; report generation tokens and actual prompt tokens. Use streaming where available. Record per-token latency p50/p95 only when individual token events are observable, otherwise label chunk latency or N/A.
- Sampled device VRAM peak, host VRAM delta vs idle, process RSS, minimum guest/host available memory, paging/swap, GPU utilization, temperature, clocks, power where available. Host and guest RAM are overlapping views, not additive. Peak samples are lower bounds. Energy per token only if power instrumentation supports a defensible integral; otherwise N/A.
- Relative throughput GPU/CPU and hybrid/CPU from same synthetic phase, workload and settings; report overhead/placement differences without causal claims. All raw failures included even if excluded from valid statistics.

Proposed evidence directory: AlbertIQ/evidence/EXP-001/<run-id>/ with inventory.json, artifact-manifest.json, commands.log, model-placement.log, benchmark-raw.jsonl, requests.jsonl, telemetry.csv, validation.json, summary.md and SHA256SUMS. Store exact corpus, expected values, code/harness version (if approved), configuration and host/guest time alignment. Record missing metrics as null with reason; no substituted zeros. Retain private raw logs locally; share redacted evidence. Each test has PASS / FAIL / BLOCKED / INCONCLUSIVE / NOT_APPLICABLE (with rationale). No silent retries or removal of outliers.

## 7. Approval and reproducibility gates

- G2a: owner approves this design, limits, and read-only inventory phase. No software installation, downloads, build, execution of inference or configuration change under this draft.
- G2b: review inventory; propose exact artifact versions and URLs, verify supported settings, required space, compatibility and activation/staging steps. Obtain explicit setup authorization before any required installation/download. After approved staging, hash artifacts and freeze the manifest and exact reproducible commands; owner reviews final run manifest and approves smoke test and benchmark execution.
- G3: execute approved smoke test then T01–T07, stopping on safety or validity blockers. If a mode cannot run, log BLOCKED or FAIL, and seek approval for a reduced experiment. A partial baseline is not a full H1 pass.
- G4: inspect evidence, retain/iterate/reduce/pause/reject H1. Full experiment acceptance requires all seven mandatory test IDs pass, no critical missing evidence and complete validated manifest; combined pg and optional telemetry may be N/A with reason. CV >10% is inconclusive rather than evidence of poor hardware. An approved narrower run must be labeled partial.

## 8. Results, limitations and documentation updates

Experimental evidence: NONE. All resource numbers except historical inventory and documented model estimates are proposed operational guardrails or settings; no measured speed, thermals, memory fit, model correctness, or software compatibility available. Main limitations: one physical GPU, WSL2/WDDM confounds, small model/corpus, sampled memory peaks, potentially unavailable telemetry. No independent node, network, fault recovery or model quality claim.

After owner approval, update RESOURCE_BUDGETS.md (approved limits), EXECUTION_PLAN.md (test mapping/gate), DECISIONS.md (proposed runtime/platform with conditions), TECHNOLOGY_CANDIDATES.md (status), RESEARCH_ROADMAP.md and CHANGELOG.md (status), preserve original baseline version until a reviewed revision. After run, append evidence references, conclusions and actual budgets. Next experiment EXP-002 only after reviewing EXP-001 evidence and gating prerequisites.

## Primary-source register (from RES-001.01/.03)

- https://github.com/ggml-org/llama.cpp/blob/master/tools/llama-bench/README.md
- https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md
- https://github.com/ggml-org/llama.cpp/blob/master/tools/cli/README.md
- https://docs.nvidia.com/cuda/wsl-user-guide/index.html
- https://docs.nvidia.com/datacenter/tesla/drivers/latest/cuda-toolkit-driver-and-architecture-matrix.html
- https://learn.microsoft.com/en-us/windows/wsl/wsl-config
- https://huggingface.co/Qwen/Qwen3-4B-GGUF
- https://huggingface.co/Qwen/Qwen3-4B/blob/main/config.json

Rolling sources recorded in prior desk reviews; actual versions and capability flags must be verified at the freeze gate. No additional research or local host inspection performed to generate this protocol.
