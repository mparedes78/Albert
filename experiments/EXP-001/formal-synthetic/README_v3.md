# EXP-001 synthetic monitor correction v3

Status: candidate instrument revision, owner-approved collection policy; actual host integration and formal acceptance remain pending.

## Incident records

- PROB-003: original monitor matched the substring Active within Not Active. Session 20261221-formal-01 round 1 stopped at CPU; all 24 recorded NVIDIA thermal-state samples were Not Active, Not Active (54.66–58.09 C). v2 exact two-field parser verified by nine regression cases on MAXIOMEN. v3 retains this behavior, rejects unknown/unavailable thermal statuses and verifies the thermal state during the monitor-only preflight.
- PROB-004: v2 session 20261221-formal-02 round 1 stopped at CPU when aggregate shared GPU memory grew from baseline 138.410 MiB to peak 157.270 MiB (+18.859 MiB). At the final sample: host RAM 11180 MiB available, VRAM 5120 MiB free, guest swap zero, GPU utilization 0%, thermal flags both inactive; CPU placement log explicitly reported 0/37 layers offloaded. These observations do not prove the source of other allocations or all compute placement. The operator confirmed process-level GPU counters exist, but one dedicated-memory counter exceeded physical VRAM, demonstrating that those counters cannot be used as physical memory accounting. Historical raw logs remain on MAXIOMEN.

## Revised collection policy

Preserve the 16 MiB aggregate screening signal and log every positive aggregate delta for review. Collect Windows GPU process-memory counter instances with PID and process name alongside the original host-wide metrics. Do not sum process dedicated allocations as physical VRAM. Windows PIDs cannot prove Linux process attribution under WSL2. The monitor stops on positive direct benchmark-name shared-memory growth, a WSL-proxy counter rise above 16 MiB, or positive proxy growth accompanying an aggregate screen exceedance. Other or unknown origins are logged with review_required; collection does not equal formal acceptance. These are conservative correlation rules, not verified attribution. A proxy can belong to unrelated WSL activity, and some WSL allocations may be charged to other Windows processes. A formal T06 PASS is not permitted with unresolved attribution. All original RAM, physical VRAM, disk, swap, paging, time, evidence-size, and thermal controls remain enabled. Missing process counters or unrecognized thermal states block collection. No changes to model, benchmark arguments, sample counts, or physical power limits.

v3 includes fourteen local unit tests (including synthetic counter scenarios, not actual Windows telemetry). Preflight on MAXIOMEN is required before any measured run. Use a fresh session; retain all previous artifacts unchanged. Do not share process names/PIDs or unredacted logs publicly.

## WSL2 commands

    cd "$HOME/AlbertIQ/experiments/EXP-001/formal-synthetic"
    python3 -m unittest test_synthetic_v3 -v
    python3 run_synthetic_v3.py --session 20261221-formal-03 --check

If READY, review output before launching round 1. AC, Performance and safe operating conditions must be operator confirmed. Original run ordering and workload remain unchanged. Results marked COLLECTED are evidence only; they are not final EXP-001 acceptance.
