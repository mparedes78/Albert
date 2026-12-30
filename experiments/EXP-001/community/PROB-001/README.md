# AlbertIQ Research — supplementary upstream case PROB-001

**Date:** 2026-12-20 | **Status:** Diagnostic reproduction completed / report pending owner review | **Target:** ggml-org/llama.cpp open-source community

This package documents an additional observed infrastructure case of a known class of CPU thread-scaling and synchronization problems. It does not claim a new bug, novel workaround, patch, or confirmed root cause. Controlled repeated evidence is available; review the final draft and redact local data before posting.

Merge the included AlbertIQ directory into the existing research node repository, retaining existing artifacts, experiments and the v0.1.4 problem records. No files from that baseline are replaced.

## Contents

- GITHUB_REPORT_DRAFT.md — English provisional report (supplemental evidence, not a new bug claim).
- TEST_PLAN.md — predeclared A/B matrix, controls and acceptance gate.
- REFERENCES.md — documented prior cases and differences.
- run_ab.py — stdlib-only diagnostic runner; no installs, builds, driver or global settings changes.
- test_runner.py — automation self-tests, mocked benchmark results only.

## Run on MAXIOMEN (WSL2)

Before running: connect AC, select owner-approved OMEN Performance without changing power limits, close competing applications, confirm host available RAM >=4 GiB and host backing-volume free >=10 GiB, guest reserve >=2 GiB available RAM and >=10 GiB free disk; observe thermal state. Do not proceed during throttling, instability, or runaway paging. The script checks guest limits; host checks remain operator responsibilities.

```bash
cd ~/AlbertIQ/experiments/EXP-001/community/PROB-001
python3 run_ab_v2.py --confirm-preconditions
```

One invocation executes 18 bounded cases; worst-case benchmark execution time 18 minutes (60 s x 18), plus staging/hash and cooldown delays. Preliminary results suggest roughly 6 minutes may be spent on slow controls alone; actual runtime is unknown. Ctrl+C cancels the active subprocess and records interrupted status. Do not run the thread sweep or another inference concurrently.

Outputs are saved locally in:

```text
~/AlbertIQ/evidence/EXP-001/PROB-001/github-ab/<UTC-run-id>/
  manifest.json
  inventory.txt
  runs/<case-id>/{stdout.jsonl,stderr.log,telemetry.jsonl,metadata.json}
  results.csv
  PUBLIC_RESULTS.md
  SHA256SUMS
```

Send the contents of PUBLIC_RESULTS.md back for review. Raw artifacts contain local filesystem paths; review and redact before sharing publicly. Do not post model files, usernames, serials, unrelated hardware processes, full paths, or unreviewed raw logs. PUBLIC_RESULTS.md is a sanitized summary, not proof of full protocol acceptance. The target GitHub issue/discussion is selected after assessing the completed evidence; nothing is posted automatically. Keep the existing local PROB-001 and WA-001 records as historical observations.

The EXP-001 formal baseline remains distinct. This package only runs synthetic tg8 CPU diagnostics with the CPU-only b13368 package. Compare actual A/B runs, not previous unmatched runs.

## Completed run and parser correction

The original runner and its original tests remain as historical artifacts. Use run_ab_v2.py for future invocations. See REPROCESSING.md for the offline correction, test_runner_v2.py for updated unit tests, and GITHUB_REPORT_FINAL.md for the reviewed-results draft. No need to rerun the completed A/B experiment solely because of the parser mismatch.
