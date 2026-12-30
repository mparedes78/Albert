# EXP-002 — C2.2C-B1 private source evidence and replay

## Objective and hypothesis

Collect a bounded private source-extract ledger in one optional integrated
diagnostic and re-normalize it to detect mismatches against the normalized
snapshot. Exact physical GPU identity must be comparable without publishing
UUIDs. This is part of C2.2C implementation, not formal execution.

## Requirements and architecture

- Preserve C2.2B provider calls, Windows Job Object lifecycle and guard budgets.
- Retain only selected data already received by the existing adapters, in
  `provider-extracts.private.json` inside the per-run private Linux directory.
  No additional provider query, raw environment dump, process inventory or
  external service. GPU UUIDs are private; not printed or included in report.
- Each provider record retains source reference, scope association via the
  snapshot provider, original timestamps, status, reason, version field and
  typed parsed input. Field status and reason survive JSON serialization.
- Resolve every observation/provider evidence reference and replay the existing
  normalizers; compare schema version, node/context aliases, entities, providers
  and observations, including values/status/timing. Test GPU identity and
  dedicated total across native initial/post and guest query; retain post source.
- Supply a private triplet comparison primitive for independently verified
  bundles (no formal triplet collected here). Exact private GPU UUID and total
  consistency is stronger than alias comparison, not proof of host identity.
- Record actual reported PowerShell runtime, guest Python/kernel and NVML library
  versions separately. Do not invent exact CIM or NVIDIA CLI/lscpu versions or
  executable hashes; mark them pending. The driver version is not the tool version.
- Require owner-only run-directory permissions, exclusive owner-only file creation,
  existing 1 MiB file/30 MiB diagnostic evidence limits and SHA-256 sealing.
  Resource guard is applied before and after extra replay/write work.
- Diagnostic only: use `--probe --backing-drive C: --retain-private-source`.
  Normal C2.2B diagnostic remains available without the retention flag.
  Do not export or attach the private source file.

## Tests and acceptance

C2.2C-A: 190/190 target regression confirmed by owner on 2026-12-21.
C2.2C-B1: 12 additional offline tests, 202/202 development regression
(37 contract, 48 adapters, 117 integration). Target tests and single integrated
diagnostic with private retention pending. See C2_2C_B1_OFFLINE_TEST_RESULTS.txt.

Fixture coverage: replay complete records; JSON round trip; absent reference;
timestamp mismatch; changed source value; unexpected nested host field;
incorrect observation reference; post GPU mismatch; cross-bundle GPU identity
match/conflict; exclusive private file permissions and seal; reject non-private
directory; reject oversized evidence. No hardware activity in fixture suite.

Expected diagnostic report: source_extract_replay PASS, reference_count 14,
observation_count 42 (based on last target capture), same_capture_gpu_identity
CONSISTENT, exact_provider_versions PENDING. Existing resource guards and
overall diagnostic status still apply. Target counts may vary; unexplained
changes reviewable. No formal gates inferred.

## Limitations and next checkpoints

Parsed source extracts are not complete raw provider evidence. In particular
procfs source bytes, cgroup ancestry and native command streams are not all
retained, and source replay alone cannot establish truth or full provenance.
Failed captures prior to assembly do not yet retain every partial provider
extract. File integrity does not establish data authenticity. A private
triplet comparison requires independently verified bundles and does not
establish stable host backing by itself. Exact executable version inventory,
provider timing and complete bounded evidence, formal cancellation and
aggregate experiment accounting, public privacy allowlist and formal gate
evaluation remain required. No claim of formal acceptance, operational
portability or additional node support.

No changes to schema or budgets. Formal gates: NOT RUN.
