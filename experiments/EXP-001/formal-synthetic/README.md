# EXP-001 — Synthetic benchmark automation (candidate v1)

## Scope and approval

This package adds a bounded, stdlib-only runner; it does not install packages, change global settings, remove evidence, or start a service. The first action is a monitor-only preflight. The operator must review this profile before launching measured rounds. Earlier diagnostic results remain separate. This runner has not been exercised on MAXIOMEN; only local mock/unit tests have been run.

- Same pinned CUDA-capable llama.cpp b13368 (7b923e60a), same Qwen3-4B Q4_K_M hash, four threads (candidate from diagnostics; originally eight), process-scoped GOMP_SPINCOUNT=0 and poll=0.
- pp512, tg128, combined pg512,128, fixed batch 512 and microbatch 128, f16 K/V cache, flash attention off, default mmap, layer split. Retain tool's default warm-up; check logs for its actual behavior.
- CPU: device none, ngl 0, KV and no-op offload disabled; GPU: CUDA0, ngl 99; hybrid: CUDA0, ngl 19, to request the original protocol's 18 repeating transformer layers plus output. Actual placement must be verified. Earlier diagnostic ngl 18 offloaded only 17 repeating layers plus output.
- Round 1 CPU/GPU/hybrid (2 samples per workload); round 2 GPU/hybrid/CPU (2); round 3 hybrid/CPU/GPU (1). No automatic retries. Five samples per mode/workload in total. Service cold starts, correctness, full provenance and formal acceptance are separate work.

## Controls and limitations

Windows C: backing volume confirmed by operator. Host Windows PowerShell collects NVIDIA memory and optional thermal flags, available RAM, paging, GPU shared adapter memory and C: free space; Python records WSL guest MemAvailable, swap, disk and process RSS. Sampling is best effort near 1 s; stale/missing critical data and gaps greater than 3 s stop the run. Maintain at least 4 GiB host RAM, 2 GiB guest RAM, 1 GiB dedicated VRAM and 10 GiB disk reserves. Stop on GPU allocation delta above the approved envelope, guest swap use, sustained paging/thermal slowdown when observable, or aggregate shared GPU growth above a conservative 16 MiB screening threshold. Any lower/non-attributable shared memory growth still requires human review; these aggregate counters do not prove attribution. Optional thermal flag availability and actual interval coverage must be reviewed. Stop manually on vendor thermal warnings or instability. Sampling may miss transient peaks. A 25 MiB per-mode evidence cap and session guard conservatively limit the 250 MiB evidence budget.

The runner checks pinned hashes and records dynamic library resolutions, help, command, stdout/stderr, telemetry, status and checksums. Dependency hashes, archive provenance, and host operating conditions require separate review; no formal T01–T07 acceptance is asserted. JSON results are checked for build, thread/layer settings and expected workload/sample counts; placement string checks are preliminary and logs must be reviewed. The initial check can fail on actual host interoperability/telemetry and the benchmark parser can fail on actual output schema; retain evidence and correct explicitly, never silently rerun. If a session fails, use a new explicit session ID only after review; no directory is overwritten. A completed round remains independently stored.

## Execution on WSL2

After placing this directory beneath the existing WSL AlbertIQ repository:

    cd "$HOME/AlbertIQ/experiments/EXP-001/formal-synthetic"
    python3 -m unittest test_synthetic -v
    python3 run_synthetic.py --session 20261221-formal-01 --check

The monitor check invokes help, ldd and artifact hashing, not inference. Send status output for review. Only after the operator confirms AC, OMEN Performance, idle competing workloads, normal temperatures and the profile, run:

    python3 run_synthetic.py --session 20261221-formal-01 --round 1 --confirm-preconditions

Rounds 2 and 3 use their respective number, separately after reviewing preceding evidence. Each mode can take up to 600 seconds plus idle checks, and there is no automatic retry. Stop with Ctrl+C if necessary; evidence is preserved on a controlled exit.

Evidence: ~/AlbertIQ/evidence/EXP-001/formal-synthetic/<session>/<check or round-N>/, private paths and raw logs. Review/redact before sharing. Service correctness/cold tests and all formal gate review remain pending.
