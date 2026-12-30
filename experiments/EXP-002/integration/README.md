# EXP-002 Phase C1 — Integrated target readiness

Baseline: AlbertIQ Research v0.1.7-draft plus Phase A and B overlays.
Implementation status: integrated readiness preview and evidence verification implemented; formal experiment still NOT RUN.

## Run on MAXIOMEN (read-only readiness, not a formal trial)
The owner reported that all 37 contract and 42 adapter tests passed in WSL. From the already extracted Windows project:
```bash
cd /mnt/c/AlbertIQ/experiments/EXP-002/integration
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -q test_integration
PYTHONDONTWRITEBYTECODE=1 python3 run_exp002.py --preflight
```
No installation, model invocation, elevated rights, PowerShell execution-policy changes or WSL config changes. If PowerShell script execution is restricted, the program stops; do not bypass policy. Report only the printed summary and evidence run ID; keep snapshot.private.json local. If STOPPED or REVIEW, retain evidence and resolve the reported cause instead of rerunning blindly. Output stored under ~/AlbertIQ/evidence/EXP-002/readiness/<run-id>; the full capability preview remains private. Verify an existing readiness folder without any hardware query:
```bash
PYTHONDONTWRITEBYTECODE=1 python3 run_exp002.py --verify "$HOME/AlbertIQ/evidence/EXP-002/readiness/<run-id>"
```

## Scope
One target-specific, bounded read-only readiness preview, not one of the three formal measured snapshots. The entry point checks WSL2/host association via Windows distribution registration, reads the backing volume letter without exporting private paths or registry identifiers, samples reserve counters, integrates existing adapters and validates the resulting snapshot. Host and guest GPU identity requires exact private matching, not index/model guessing. The script emits only a compact report while keeping normalized snapshot private. Source files and output hashes are sealed in each run's evidence manifest. Integrity is not measurement validity or attestation.

No formal implementation/readiness PASS is inferred from merely printing READY-FOR-FORMAL-RUNNER-REVIEW; it means observed readiness fields and preview structural checks passed. Required provider failures and reserves stop the readiness operation. The program deliberately does not provide a formal execution flag until the formal monitor, collection and acceptance gates are ready.

## Implemented bounds
One readiness deadline of 60 s across provider actions; bounded command pipe output (1 MiB combined), per-command deadline <=15 s, Linux query process-group cleanup, sampled guest collector process-tree RSS <=128 MiB, guest RAM and disk checks while commands run, pre/post host RAM/backing-volume/free dedicated VRAM checks. Evidence files <=1 MiB, total evidence per readiness run <=30 MiB. These are not formal measurements of Windows process-tree RSS or continuous Windows monitoring. A WSL interop process termination is not proof of Windows child cleanup; provider operation timeout is specified and formal ownership/cleanup needs validation.

## Evidence and privacy
Readiness report is minimal; raw provider output, raw GPU UUID, hostname, account, distributor name, file paths, registry paths and stderr are not printed or persisted by design. Private snapshot is not a public export. The Windows registry lookup and GPU identifiers are used only transiently in memory. No reports from this readiness mode are to be treated as the formal EXP-002 dataset.

## Development verification
11 offline integration tests cover merged fixture snapshot, mocked end-to-end readiness, reserve boundary checks, bounded local synthetic subprocesses, timeout, malformed guard values, and evidence integrity. No real provider calls were made in the development sandbox. Included test log records this execution. A/B still contain their earlier 79 offline tests.

## Next gate
Use the actual MAXIOMEN readiness report to resolve provider/PowerShell access and resource monitoring constraints. Formal three-capture orchestration, verified host monitoring <=1 s where feasible, sampled Windows process-tree RSS, actual provider versions, robust cleanup, evidence and privacy review, dynamic freshness at consumer evaluation, stable aliases across snapshots and full acceptance report remain pending. C1 is a concrete prerequisite, not a final design release. No formal EXP-002 gate is PASS. No change to EXP-001.
