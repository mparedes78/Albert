# EXP-001-T08 | Independent model placement on MAXIOMEN

Checkpoint 0.1.0-draft • 2026-12-29 • Preliminary evidence

This additive package preserves the original EXP-001 qualified closure and EXP-002 work. Merge the AlbertIQ directory into the project root's parent. It adds only the T08 directory. No runner or automatic configuration changes are included.

## Question and evidence

Can a WSL2 llama.cpp process generate text while Windows Ollama embeds inputs on CPU within the existing reserves? Both endpoints returned usable results in C.1. Simultaneous processing and exact CUDA placement remain unverified. A previous attempt crossed the host reserve without a reported out-of-memory error.

[Profile](profile.json) stores the requested settings and complete C.1 request bodies. [Observations](observations.json) separates runs. B used one input and a shorter residency period. Never use B as the 16-input control. The two environments share physical RAM. Do not add their available memory figures.

## Reuse and next test

1. Use the existing EXP-001 artifacts. Resolve the model path and runtime libraries locally. Verify the GPU layer log and CPU placement. Record power mode, background workload, model hashes and actual residency. The 7 GiB pre-load target is advisory.
2. For C.2 keep both models warm and resident, varying only the active requests. Exclude warm-ups, rotate conditions and collect five measured repetitions per condition. Preserve each attempt and record any deviations.
3. Capture monotonic request start and finish times in one client, server execution intervals on a common timeline and synchronized resource samples. HTTP overlap alone cannot establish compute overlap. Apply the profile reserves and review the original EXP-001 controls before formal use.
4. Check both HTTP responses, generated text and every embedding shape. Compare matched workload latencies and throughput only. Keep unsuccessful runs. Treat missing placement, overlap or resource evidence as inconclusive for that claim.

## Measurement limitations

The PowerShell summary failed to parse after the requests. Individual fields were recovered from existing objects. The 10,031 ms stopwatch spanned interactive commands. The 45.24 tokens/s observation is not a threshold or a comparison with synthetic tg128. Reload samples do not cover the inference interval. Neither Whisper nor 8B placement was tested.

Keep profile versions immutable once referenced. Add future observations under new run IDs with the profile version, timestamps, telemetry and evidence paths. No global scheduler decision follows from this checkpoint.
