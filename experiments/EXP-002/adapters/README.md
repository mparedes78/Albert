# EXP-002 Phase B — Discovery adapters
Status: prototype implemented; synthetic verification only. Formal experiment NOT RUN.
Baseline: AlbertIQ Research v0.1.7-draft + unchanged Phase A contract 0.1.0-draft.

## Installation and offline verification
This additive overlay adds experiments/EXP-002/adapters only. Keep the Phase A contract directory as its sibling. No baseline files are replaced. From adapters, use already available Python 3.12 and jsonschema 4.26.0:
```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_adapters
```
Do not invoke native_sources provider entry points directly now. Phase C must enforce the preflight/readiness gates and owner execution authorization. No dependencies should be downloaded without approval.

## Components and reuse
- discovery.py: provider-neutral timed results, status, source fields, units and normalization container compatible with unchanged Phase A schema.
- linux_adapter.py: parse lscpu JSON, intersection of per-CPU reported ISA flags, /proc/meminfo KiB-to-byte conversion, cgroup v2 mount mapping and ancestor ceilings. Never report virtual processors as physical cores.
- windows_adapter.py and windows_inventory.ps1: narrow allowlisted CIM subset adapted from scripts/EXP-001_T01_Inventory.ps1 (CPU topology, memory modules, OS, fixed volume); available-byte counter separate from installed-memory capacity. Do not reuse full EXP-001 collector because its extra metadata and runtime exceed the experiment's scope. No execution-policy bypass, WSL launch, package installation or config mutation.
- nvidia_adapter.py: selective existing nvidia-smi CSV format and memory units; distinguish zero, malformed and unsupported queries. Device UUID held in transient private probe memory only; it is not serialized to the normalized schema. Reconciliation requires unique exact UUID match and independently confirmed same physical host. Model name, index or capacity alone cannot establish identity. Keep both view observations, flag conflicting comparable totals and exclude unresolved views from aggregation; summary returns unknown if identity or capacity is unresolved and never sums guest VRAM in addition to physical VRAM.
- native_sources.py: read-only entry points with fixed source commands, timeout and classified missing/permission/nonzero/malformed responses; no provider access at module import. Windows and Linux provider entry points have not been executed on their intended systems.

## Verification evidence
42 synthetic adapter tests, including a merged host/guest/GPU snapshot validated by Phase A, failure classification with mocked command results, cgroup hierarchy, UUID ambiguity, conflicting capacity, absent GPU, zero VRAM, no UUID serialization, and no double-counting. Additionally reran all 37 Phase A tests unchanged. See preserved test logs. Results are development verification, not formal EXP002-T01–T07 outcomes. Synthetic values do not represent MAXIOMEN. No direct hardware probes or hardware execution.

## Remaining work (Phase C)
- Implement controlled orchestration, physical-host/guest association evidence, stable project aliases independent of enumeration order (current per-view GPU slots are deterministic only for a single sample), exact provider executable versions and artifact hashes, evidence manifest, and normalization across runs. Current probes record observation time at query completion, not simultaneous measurement. A configured guest/host ID mapping needs independent corroboration; never infer host identity from UUID alone.
- Determine whether the cgroup root is genuinely global and ancestors visible; the source defaults to conservative unknown for hard ceilings when root visibility is unconfirmed. Record per-provider source provenance with actual version rather than placeholder labels. Validate host backing disk for WSL; default drive selection C: is a configured candidate, not evidence. Do not treat guest filesystem free space as host backing disk headroom.
- Capture actual power profile, including vendor/operator context, and optional runtime visibility without initializing inference. Windows PowerShell script and WSL interop paths need verification on target only after authorization. No model or runtime capability claims from binary presence.
- Harden subprocess runner with bounded streaming output, cleanup of own query process tree, overall deadline, maximum RSS/evidence/disk limits, monitor reserve telemetry and safe stop behavior before any formal execution. Current subprocess timeout is per call and output cap checked after buffering, not a hard peak bound. No measured overhead or complete safety guard is claimed.
- Formal privacy allowlist, no raw sensitive identifier persistence/export, private evidence retention and integrity, conflict reporting, missing-metric gates, repeated sampling, stale checks, acceptance and roadmap updates. The private UUID exists in memory while normalizing; do not print Probe.data or serialize whole objects, and ensure Phase C evidence sanitization before any logging. Current code is not an authorization/attestation boundary.
- The prototype covers initial Linux/Windows/NVIDIA only. Kernel/backend portability is a contract design property; independent platform execution remains future research.

## Gate disposition
All formal hardware gates NOT RUN. Offline subset evidence supports T01 topology, T02 static types, T03 unit/status, T04 reconciliation, T05 mocked errors, T06 contract validation and T07 absence of UUIDs in normalized synthetic output, but none is a complete formal hardware gate.

## Design choices and governance
No new dependencies installed. No changes to the Phase A schema or EXP-001. Use the existing Python and PowerShell/CIM mechanisms; hwloc and psutil remain optional research candidates. The selected NVIDIA private identity query is a deliberate refinement for reliable reconciliation; no UUID persisted in this package beyond invented fixture UUIDs. Before formal execution, review this choice with owner and finalize privacy controls. Integrate and synchronize project-wide roadmap, decision register, budgets, technology candidates, changelog and dependency register during the Phase C checkpoint rather than overwriting owner's current files with this incremental overlay.
