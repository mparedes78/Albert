# EXP-001 synthetic v4 — owner-approved provisional accelerated shared-memory budget

## Evidence and rationale

Session 20261221-formal-03 round 1 CPU completed all six samples (pp512: 90.5656, 87.7735 t/s; tg128: 10.9331, 11.5853 t/s; combined: 35.7477, 36.2715 t/s). GPU then stopped under v3 policy at +88,080,384 bytes (84 MiB) aggregate shared GPU memory and the same increase in the vmwp counter instance. The GPU log reported 37/37 layers offloaded, CUDA0 model 2375.91 MiB, KV 72.00 MiB and compute 80.44 MiB; CUDA_Host output 0.58 MiB and compute 6.25 MiB. These allocations do not explain all 84 MiB. The Windows worker attribution is a correlation, not proof of Linux-process ownership or VRAM spill. References:
- NVIDIA CUDA Programming Guide, Unified and System Memory: https://docs.nvidia.com/cuda/cuda-programming-guide/02-basics/understanding-memory.html
- NVIDIA CUDA on WSL User Guide: https://docs.nvidia.com/cuda/wsl-user-guide/index.html
- Microsoft GPU segments: https://learn.microsoft.com/en-us/windows-hardware/drivers/display/gpu-segments

The owner approved a provisional 256 MiB incremental shared-memory envelope for accelerated and hybrid collection, approximately three times the observed 84 MiB. This is an experimental budget, not a vendor recommendation or a validated required allocation. The existing 16 MiB screening event remains recorded. Stop GPU/hybrid when aggregate shared growth or a direct/proxy per-instance growth exceeds 256 MiB. CPU retains v3 screening; unknown origin and all positive growth require review. Keep physical GPU, host/guest RAM, disk, swap, paging, thermal, time and placement checks unchanged. The evidence budget guard now counts all formal-synthetic attempts collectively. Process counters are indicative, not additive physical allocations.

## Resume without modifying original evidence

A new session runs GPU then hybrid after verifying the v3 round's entire SHA256SUMS, artifact identities, CPU configuration, exit status, parsed samples, and placement log. The v4 summary references the prior CPU evidence by digest and records the segmented round and policy change. No CPU run is repeated in round 1. Preserve the original source round; do not overwrite, move or delete it while this experiment is under review. Later rounds continue with the original rotated ordering. Source and resumed times differ; this is a comparison confounder and requires owner review. Formal T06 and EXP-001 remain open pending all review and service correctness testing.

## WSL2

    cd "$HOME/AlbertIQ/experiments/EXP-001/formal-synthetic"
    python3 -m unittest test_synthetic_v4 -v
    python3 run_synthetic_v4.py --session 20261221-formal-04 --check

Only after READY and operator confirmation of AC, Performance, normal thermals, idle workloads and approved profile:

    python3 run_synthetic_v4.py --session 20261221-formal-04 --round 1 --resume-cpu-from 20261221-formal-03 --confirm-preconditions

Unit tests are synthetic, not experiments on MAXIOMEN. Review raw logs privately and scrub PID/process/path data before external sharing. No benchmark runs automatically during the monitor check.
