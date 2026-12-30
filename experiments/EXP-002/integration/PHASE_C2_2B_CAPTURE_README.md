# EXP-002 — Phase C2.2B: Single integrated capture diagnostic

Status: implementation checked with offline fixtures; MAXIOMEN integrated diagnostic NOT RUN. Owner approved C2.2B. This is not one of the three formal measured snapshots and does not enable the formal runner.

## Architecture and reuse

A WSL coordinator starts an already installed Windows Python executable directly through bounded WSL interop. An internal native Windows worker performs a fresh registered-distribution/backing-drive check and runs the existing read-only host-context, NVIDIA, and CIM providers under the C2.2A native Job Object + bounded pipe mechanism. Initial NVIDIA query establishes the host guard and signals a private `ready` frame. Guest collection starts only on that frame and runs the existing Linux/NVIDIA adapters while Windows continues collecting. The final Windows NVIDIA query is a reserve check. WSL validates that the guest and capture provider windows are enclosed by the host sampling window (UTC; mismatches stop rather than silently adjusting clocks). Native worker has no persistent service, no arbitrary command endpoint and no network interface.

The Windows controller samples RAM/disk/RSS at provider boundaries and during provider activity, tracks the gap across all host providers, and reuses the installed NVIDIA driver NVML library directly through stdlib ctypes for device-level free dedicated VRAM in those same samples. This avoids a second concurrent nvidia-smi process in the observed ~19 MiB RSS margin. NVML availability/ABI/overhead not yet validated on MAXIOMEN. Only the library at a fixed System32 or NVIDIA NVSMI install path is eligible; no DLL downloaded, no driver change, no CUDA model/compute workload. If unavailable/incompatible, stop for review. `nvmlDeviceGetMemoryInfo` v1 reports bytes with its own semantics; compare NVML UUID set privately with the NVIDIA CSV UUID set, enforce both source free reserves, compare NVML total floored to MiB to nvidia-smi's total. If totals disagree, STOPPED (do not assert equal semantics); sorted capacity values only included for diagnosis. Dynamic free readings at different times need not be equal. NVML does not establish per-process GPU attribution.

## Bounds and evidence

- WSL integrated diagnostic <=60 s; native worker local deadline <=50 s to leave coordination headroom; provider <=15 s, with existing cleanup budget. Actual synchronous native API calls may exceed a deadline; fail on measured overrun, not a hard asynchronous interruption guarantee. If WSL interop breaks, local worker has its own deadline and owned job cleanup, but WSL process-group termination is not proof of remote cleanup. A missing native completion/guard report stops the diagnostic. Formal cancellation/cleanup on unexpected interop failure remains an open gate.
- Host samples <=1 s apart across provider activity and boundaries; guest guard samples <=1 s (including calls/IPC waits), checks guest and evidence disk, RAM, and Linux process-tree RSS. Underlying OS counters are sampled, not atomic or proof of no transient breach. Do not treat a brief sampling window as a general thermal/performance benchmark.
- Host and guest per-context RSS <=128 MiB; RAM >=4 GiB host and >=2 GiB guest; backing/guest/evidence disk >=10 GiB; dedicated VRAM >=1 GiB; actual host sample and guest monitor windows must satisfy the enclosing interval; host-provider natural completion and verified-empty required. No cap relaxation.
- Private IPC bounded to 1 MiB combined; protocol frames ready + result only. Raw host JSON/CSV including private device IDs is transferred only in memory to WSL (do not invoke the native worker directly or copy raw IPC). Existing normalization/schema/semantic validator used; snapshot.private.json written locally in WSL along with compact report and source hash manifest, each <=1 MiB; total evidence <=30 MiB; seal and verify SHA-256 ledger. No raw provider stdout, UUIDs, hostname, credentials, paths or stderr printed. Diagnostic does not satisfy formal raw source extract, exact provider version, complete provenance or public export privacy criteria. A future formal collector must address those.
- C2.1/C2.2A evidence and protocol unchanged. All formal T01–T07 remain NOT RUN. No claim of multi-node operation, backend portability or scheduling feasibility.

## Offline verification

37/37 contract + 48/48 adapters + 81/81 integration = 166/166 tests. 26 new integration tests: private framing/limits/ordering, fixture subprocess transport, host/guest coverage, host guard/capacity/identity checks, NVML memory struct and mocked low VRAM/error, schema validation of integrated fixture snapshot with no raw UUID, resource/cleanup/association rejection. Native NVML and Windows cross-OS IPC behavior not executed in development. New implementation remains subject to target review. Full results C2_2B_OFFLINE_TEST_RESULTS.txt.

## Target diagnostic (after owner review)

Apply conflict-checked source patch, rerun WSL regression suites, and then execute **once** from WSL:

```bash
cd /mnt/c/AlbertIQ/experiments/EXP-002/integration
PYTHONDONTWRITEBYTECODE=1 python3 run_capture_c22b.py --probe --backing-drive C:
```

C: is the previously verified backing volume; if target config changed, stop and review. One integrated capture only. Expected `INTEGRATED-CAPTURE-PROBE-PASS`, verified evidence, both sample gaps <=1 s, reserves/RSS within limits, no missing required observations, schema issues zero, positively reconciled physical GPU capacity. Preserve STOPPED/REVIEW evidence and report compact output; do not rerun blindly. WSL evidence under ~/AlbertIQ/evidence/EXP-002/c2-integrated/<run-id>. Do not share snapshot.private.json.

## Primary references

- NVIDIA NVML device queries: https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html
- Microsoft Win32 Job Objects: https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects
- Microsoft PeekNamedPipe: https://learn.microsoft.com/en-us/windows/win32/api/namedpipeapi/nf-namedpipeapi-peeknamedpipe

Next: after target diagnostic, review actual coverage/provenance and implement the three-capture orchestration and T01–T07 gate evaluation separately. Formal run requires separate explicit approval.
