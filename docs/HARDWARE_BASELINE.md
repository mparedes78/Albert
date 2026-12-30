# Hardware baseline — MAXIOMEN / Research Node 001

Recorded from user-provided Windows system information, PowerShell and NVIDIA-SMI output dated December 17–18, 2026. Values are snapshots, not current telemetry or benchmark results.

| Item | Reported value |
|---|---|
| Host | MAXIOMEN, HP OMEN Slim Gaming Laptop 16-an0xxx |
| SKU / board | BM7B9UA#ABA / HP 8D40 |
| CPU | Intel Core Ultra 9 285H, 16 cores / 16 logical processors |
| Cache | L2 28 MiB, L3 24 MiB (reported WMI) |
| GPU | NVIDIA GeForce RTX 5070 Laptop, WDDM |
| VRAM | 8151 MiB total; 1736 MiB used, 6415 MiB free at sample |
| GPU snapshot | 53 °C, 13 W / 60 W reported cap, 0% utilization |
| NVIDIA driver | 621.40; CUDA UMD compatibility reported 13.5 |
| Installed memory | 32 GiB, 2 × 16 GiB Kingston 9905790-210.A00G DDR5-5600 |
| Firmware memory array | 67,108,864 KiB maximum (64 GiB), 2 slots |
| Storage | KIOXIA KBG60ZNV1T02 NVMe SSD, 1,024,209,543,168 bytes, Healthy |
| OS | Windows 11 Home, 10.0.26300 build 26300 |
| Firmware | AMI F.13, 2026-01-21, UEFI; Secure Boot on |
| Virtualization | Hypervisor detected, VBS running, DMA protection on |
| WSL | WSL2 available; docker-desktop is default distribution, stopped |
| Existing models | Ollama: Qwen3 8B/14B, DeepSeek R1 14B, EmbeddingGemma mentioned |

The reported 60 W limit is a snapshot and may not reflect every power profile. CUDA toolkit presence is unverified; driver compatibility is not proof of toolkit installation. Physical RAM maximum is firmware-reported, not independently confirmed by HP. SSD expansion bay and thermal/physical compatibility are unknown.

## Planned upgrades (not required for research)

After financial priorities are addressed, owner intends to replace both 16 GiB modules with 2 × 32 GiB modules and increase storage to 4 TB. If an additional compatible M.2 slot exists, keeping the original 1 TB drive may be possible. Verify official specifications, form factor, firmware, thermals and compatibility before purchasing. GPU VRAM remains unchanged. No purchase or spending is required for the initial experiments.

## Initial lab proposal

Run a controlled independent Linux distribution under WSL2 (Ubuntu 24.04 LTS was suggested), with native processes and containers as logical nodes. Inject process termination, delay, bandwidth restriction and disconnection where the environment supports them. Resource limits approximate heterogeneous capabilities, not independent hardware. WSL2 is sufficient to start; native Linux may be required later for driver/kernel experiments or unbiased native performance measurements.

A candidate virtual topology includes a coordinator, GPU inference worker, CPU inference worker and recovery worker. These are logical roles, not a permanently centralized design. All share one host and the same physical GPU. Real multi-GPU speedup, inter-host bandwidth and physical failover require additional devices or access to another system. Small models can establish the mechanics before larger ones are attempted; measure memory including weights, runtime buffers and KV cache rather than using weight count alone.

## Pending inventory commands (read-only)

```powershell
nvcc --version
docker --version
docker compose version
wsl --status
wsl --list --verbose
nvidia-smi
Get-PhysicalDisk
Get-CimInstance Win32_PhysicalMemoryArray
```

Also determine free SSD space, power profile, WSL GPU availability, compiler/runtime versions, and reproducible model hashes. Do not configure or install anything just to complete this documentation.

## MAXIOMEN WSL2 diagnostic observations — 2026-12-20

For the current CPU/GPU infrastructure and OpenMP runtime observations see [PROB-001](problems/PROB-001_OpenMP_CPU_Stall_WSL2.md). Host has heterogeneous Intel 6 P / 8 E / 2 LP-E cores; guest exposed 16 vCPUs with no P/E distinction in lscpu output. CUDA device discovery and synthetic inference were observed using scoped library path. Guest affinity does not establish physical core assignment. Snapshot data is not peak telemetry.
