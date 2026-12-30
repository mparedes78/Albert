# EXP-001 — Service validation v1 (T05/T07)

## Objective

Validate the fixed response contract, process-cold load/first response, warm latency and token counts for the pinned Qwen3-4B Q4_K_M on CPU, GPU and hybrid. Use the existing monitor v4 with a verified script SHA-256. No external service, packages, model downloads or custom inference engine. Local HTTP server bound to 127.0.0.1 on an ephemeral port, one slot and sequential requests; server terminates at the end of each block. Do not expose it to a LAN or public interface.

## Profile and acceptance

Reuse four threads (generation/batch), poll 0, context 2048, batch 512, microbatch 128, f16 K/V, flash attention off, process-scoped GOMP_SPINCOUNT=0, pinned server/model hashes, CPU device none and no offload, GPU ngl 99, hybrid ngl 19 (18 repeating plus output; verify logs). Qwen non-thinking mode uses --reasoning off and enable_thinking=false, official embedded Jinja template, no prompt caching, temperature 0 and seed 42 per the approved experimental protocol, maximum 32 generated tokens. Greedy decoding is an experimental fixed setting, not a Qwen universal recommendation. No tools or conversation history.

- Per mode three process-cold loads, first P01 response then one excluded P01 warm-up per load.
- Warm repetitions 2+2+1 for each of P01, P02, P03, balanced round order as in synthetic run. 45 warm requests across modes; nine cold requests; nine warm-up requests. 63 total if all blocks complete.
- P01 exact trimmed 42; P02 exact trimmed CAT; P03 precisely JSON object {"status":"ok"}, reject fences, prose, extra or duplicate keys. No output repair, reasoning removal or retries. Strict cold and warm validation requires correct output, finish_reason stop, complete SSE, valid reported prompt/completion token counts, no reported cache reuse and first nonempty content event. Reject nonempty reasoning/tool deltas. These tests establish a basic response contract only.
- Record process start to HTTP health ready, request dispatch to first nonempty content event (stream event TTFT proxy, individual token boundaries may not be observable), end-to-end, raw SSE, actual reported usage, status, placement and telemetry. Missing usage, malformed stream, API incompatibility or response failures remain evidence. Transport failure stops the block; incorrect answers are retained and remaining responses can be collected. Warm-up recorded but not required for T07 cold/warm PASS.
- Reuse critical host/guest memory, disk, thermal, paging, VRAM delta and revised shared memory screening/budget of v4 (256 MiB accelerated/hybrid, CPU v3 rule); unresolved attribution remains pending. Poll best effort near 1 s with stale/gap guards. Request/readiness deadline 180 s monitored with sampling granularity, 600 s block guard. All previous synthetic results remain untouched. Unique session directories prevent accidental overwrites.

## Sources and limitations

- https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md (rolling documentation; local pinned help checked before launch; actual API response schema still requires verification).
- https://huggingface.co/Qwen/Qwen3-4B (embedded template non-thinking switch).

Local tests use a mocked loopback HTTP server and synthetic events. They do not run llama-server or GPU inference. Server help compatibility and monitor availability must be checked on MAXIOMEN. A collected block is not proof of formal EXP-001 acceptance. Retain private logs; review before sharing.

## WSL2

Install alongside the existing formal-synthetic directory (v4 monitor required).

    cd "$HOME/AlbertIQ/experiments/EXP-001/formal-service"
    python3 -m unittest test_service -v
    python3 run_service.py --session 20261221-service-01 --check

After READY and operator confirmation of AC, Performance, idle host, normal thermal state and profile:

    python3 run_service.py --session 20261221-service-01 --round 1 --confirm-preconditions

Only run later rounds after review. No automatic reruns. Evidence in ~/AlbertIQ/evidence/EXP-001/formal-service/<session>/.
