# EXP-002 — C2.2B-R1 WSL NVML guard redistribution

## Target observation and retained negative evidence

- Initial integrated single-capture diagnostic `c2-integrated-20261221T193848727044Z`: STOPPED (`host-provider-stopped:context`, `windows-rss-budget`); evidence integrity PASS; provider job cleanup verified-empty. Formal gates NOT RUN.
- Host NVML available v13.621.40; host accepted peak before rejection 50982912 bytes; actual violating sample omitted by initial implementation, so magnitude unknown. Guest sampled peak 30777344 bytes. Do not treat the accepted-only RSS as the peak of the failed invocation. No snapshot success declared.
- Owner's separate read-only WSL check confirmed installed `/usr/lib/wsl/lib/libnvidia-ml.so.1`; NVML init, count, device handle, v1 device memory and shutdown status all 0; one device, total 8151 MiB and free 4414.60546875 MiB. This check confirms memory query availability, not UUID/version functions or integrated overhead. No install or hardware changes.

## Correction and hypothesis

Move NVML from the Windows native controller to the existing WSL guest coordinator. The extra NVML residency plausibly contributed to the Windows RSS breach; exact causality not verified. Reassigning monitor responsibility uses the observed guest margin instead of increasing the 128 MiB budget. Windows continues resident host RAM/disk/job RSS sampling across providers and native NVIDIA SMI free dedicated VRAM checks at beginning/end. WSL loads the approved existing driver library through stdlib ctypes; its total/free samples are coordinated with existing WSL resource guards (250 ms target, <=1 s measured gap). Only total/free used; do not infer the unused `used` field under WDDM. Initial and forced final NVML samples must enclose the snapshot window; validate UUID match and floor-MiB capacity for the same physical device against host initial and post NVIDIA CSV plus guest CSV. All three comparisons must pass; mismatch or unsupported NVML identity/version functions stop. No pooling or double-counting; raw identity held transiently in memory. Windows native supervisor no longer loads NVML.

Host guard now reports the exact numeric sample rejected by RSS/reserve validation and includes it in the attempted peak/minima; accepted sample count/window remain separate from attempted count. Per-provider reports may still show the accepted-sample peak, so inspect `host_monitor.rejected_sample` on a breach. A STOPPED result is retained, never converted to a pass. Other bounds, capture and cleanup rules unchanged; WSL interop cancellation remains a formal-readiness limitation. This is one diagnostic only, not one of three experimental snapshots.

## Offline check

37 contract + 48 adapters + 86 integration tests = 171/171. Existing tests adapted to the new guard split; five additional cases cover guest NVML cadence, host-only guard, required three matching views, guard window rejection and unused memory counter. Exact rejected host RSS sample asserted. Native WSL UUID/version, actual monitor overhead and whole integrated operation remain NOT RUN. No new dependency, privilege or installation.

## Apply and target follow-up

Apply the conflict-checked R1 overlay; run all WSL regression tests. Then repeat the same integrated diagnostic once, only after review:

```bash
cd /mnt/c/AlbertIQ/experiments/EXP-002/integration
PYTHONDONTWRITEBYTECODE=1 python3 run_capture_c22b.py --probe --backing-drive C:
```

Expect `INTEGRATED-CAPTURE-PROBE-PASS`, host/guest/GPU windows and budgets within protocol limits, host and guest NVIDIA reconciled, `gpu_monitor.identity_capacity_comparisons` all `consistent-floor-mib`, no missing required observations, schema issues zero, evidence integrity PASS. If stopped, retain and inspect `reason`, `host_reason`, `host_monitor.rejected_sample`, `gpu_monitor` and provider reports; no blind retries. Do not share private snapshots. All formal T01–T07 remain NOT RUN.
