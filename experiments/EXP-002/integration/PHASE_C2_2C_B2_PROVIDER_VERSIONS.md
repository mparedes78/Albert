# EXP-002 — C2.2C-B2 optional provider CLI version inventory

## Objective and hypothesis

Bind the selected host/guest NVIDIA-SMI and guest lscpu CLI reported versions
to the same capture and private evidence references. Reuse fixed argv, bounded
commands and native Windows Job Object monitoring. Version queries must not
invoke inference, modify settings or export private executable paths.

## Implementation

- Opt-in only: `--probe --backing-drive C: --retain-private-source --inventory-versions`.
  Existing diagnostics remain available without the new option.
- Host: insert one fixed NVIDIA-SMI `--version` invocation after initial GPU
  query, supervised in its own native Windows Job Object; require natural
  empty completion, same selected executable and matching path/file-stat
  fingerprint across both GPU queries and version call.
- Guest: resolve the actual selected lscpu and NVIDIA-SMI executable, invoke
  their fixed `--version` commands through the existing bounded guard, use
  those same paths for source collection, and check file-stat continuity.
- Strictly parse reported CLI versions; never substitute a driver or NVML
  version. Nonzero exit, unsupported version output, malformed or duplicate
  version, changed executable, or monitor/coverage violation stops the
  affected diagnostic; no automatic retry or unbounded fallback.
- Bind three exact CLI-reported version strings to the corresponding snapshot
  provider records and private source extracts. Verify metadata binding and
  collection window during private replay. Report only version values and
  pending items, not executable paths/fingerprints or raw command output.
- Keep existing schema and budgets; verify private source replay and seal.

## Tests and acceptance

C2.2C-B1: owner-reported 202/202 target tests and successful private replay
diagnostic. See PHASE_C2_2C_B1_TARGET_RESULT.md.
C2.2C-B2: 13 new offline cases; 215/215 development tests
(37 contract, 48 adapter, 130 integration). Target regression and optional
diagnostic pending. Cases cover NVIDIA CLI vs driver parsing, duplicate/
malformed output, lscpu parsing, file-stat continuity, metadata binding,
missing host version, wrong sequence, missing inventory and invalid time window.
See C2_2C_B2_OFFLINE_TEST_RESULTS.txt.

Expected diagnostic: nine Windows invocations (one version query);
provider_version_review has three reported CLI versions; source_extract_replay
PASS, evidence integrity PASS, exact_provider_versions PENDING until full
inventory, all original resource guards satisfied. An unsupported `--version`
on MAXIOMEN is a negative finding, not permission to guess the version.

## Limits and next checkpoints

A CLI-reported version and unchanged stat fingerprint are not cryptographic
binary identity. Exact executable hashes and internal Windows CIM provider
provenance remain pending. PowerShell runtime, guest Python/kernel and NVML
library version captured as separate context, not substitutes. Existing
private source records are parsed extracts, not complete raw streams. Whole
experiment evidence budgeting, raw evidence preservation, cancellation,
stable host backing, privacy export and formal acceptance gates remain pending.
No live formal collector yet. No budget/policy/configuration changes.
Formal gates: NOT RUN.
