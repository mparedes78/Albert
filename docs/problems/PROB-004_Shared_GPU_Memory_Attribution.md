# PROB-004 — Shared GPU memory attribution

**Status:** operational collection mitigation demonstrated; causal attribution OPEN. MAXIOMEN Windows/WSL2 WDDM, b13368, 2026-12-21.

Expected: distinguish actual placement or spill from infrastructure allocation; stop on approved reserve breaches. Original aggregate 16 MiB screening rule stopped formal-02 CPU at +18.86 MiB (138.41 to 157.27). Logs 0/37 layers offloaded. v3 introduced process-attributed screening; formal-03 GPU stopped at +84 MiB, matching vmwp counter growth. Logs showed 37/37 layers offloaded, CUDA0 model 2375.91 MiB/KV 72.00/compute 80.44; CUDA_Host output 0.58/compute 6.25 MiB. This does not account for all 84 MiB. Host process counter dedicated usage exceeded physical VRAM in one snapshot; do not sum counters as physical allocations.

Service-02 CPU stopped at ~74 MiB aggregate/proxy growth, with log 0/37, CPU KV, CPU compute 42.25 MiB. The proxy is consistent with virtualized GPU infrastructure but cannot prove Linux process ownership or spill.

Research: [NVIDIA CUDA host/page-locked memory](https://docs.nvidia.com/cuda/cuda-programming-guide/02-basics/understanding-memory.html), [WSL limitations](https://docs.nvidia.com/cuda/wsl-user-guide/index.html), [WDDM GPU segments](https://learn.microsoft.com/en-us/windows-hardware/drivers/display/gpu-segments). Sources establish distinct memory types, not the observed allocation's cause.

[WA-004](../workarounds/WA-004_Shared_Memory_Budget.md) is an owner-approved collection profile. Collected synthetic max shared increments CPU/GPU/hybrid 9.12/84.00/135.34 MiB; service 77.41/85.46/85.47 MiB. All modes had pending attribution review. Physical reserve observations and acceptance limits remain separate. No general safe limit or driver defect claim.
