# CORE-006 — First Real System Capability

Date: 2026-12-31. Scope: native Windows on MAXIOMEN.
Branch: `feature/CORE-006-system-memory`, after CORE-005 integration in develop.

## Objective and hypothesis

Replace the synthetic memory provider with independent native read-only
providers without changing the actor contracts, routing, authorization or
conversational interpreter. A real observation must retain scope, metric,
bytes, source, time and freshness. No real inference or hardware claim is
accepted until the target runner completes.

## Design and implementation plan

- Adapt `GlobalMemoryStatusEx` from 007-J and the EXP-002 Windows job
  monitor, retaining visible physical RAM semantics (not installed capacity).
- Adapt the NVIDIA CLI/strict UUID and MiB parsing approach from 007-J
  and EXP-002 `adapters/nvidia_adapter.py`. Do not import whole experiments.
  At trusted startup discover only GPU UUIDs. Select the only visible GPU
  or an explicitly supplied, discovered UUID. If ambiguous/unavailable,
  do not bind a GPU subject. Query exactly that UUID per authorized read.
- Keep host and GPU providers independent; no disk query, process listing,
  GPU allocation, model loading or unrelated system access. Map only
  the four existing read-only metrics. Reject missing, malformed,
  inconsistent or mismatched data instead of interpreting it as zero.
- Record bytes, UTC start of the measurement and source; use provisional
  five-second RAM and fifteen-second NVIDIA freshness bounds. A successful
  reading may expire before use; these bounds are not validated budgets.
- Run the existing conversation and authorization boundaries with real
  providers. An automatic scripted validation checks both RAM and both
  VRAM metrics, refinement correlation and rejection of a mutation.
  Optional local llama.cpp interpretation is a separate target mode,
  with no silent fallback to scripted labels.
- Keep exact responses/observations in a local journal, and write outcome,
  per-turn elapsed time, operating system/interpretation mode, GPU
  discovery disposition and checks to a summary. Package both in a ZIP.
  GPU UUID is local diagnostic identity; do not publish the raw ZIP.

## Acceptance cases (predeclared)

| ID | Expected behavior |
|---|---|
| CORE-006-T01 | Native RAM adapter returns correct total/available metric, integer bytes and native provenance. |
| CORE-006-T02 | NVIDIA query parses exact UUID, total/free MiB-to-byte conversion, rejects unavailable/malformed/out-of-range data. |
| CORE-006-T03 | Unknown/ambiguous GPU identity is not bound implicitly; another resource remains usable. |
| CORE-006-T04 | Scope/capability policy prevents unauthorized provider calls; failures stay independent, do not fabricate values. |
| CORE-006-T05 | Freshness and subject/metric correlation are preserved through actor and conversation boundaries. |
| CORE-006-T06 | Automated target runner emits all four valid real readings, preserves correction goal/task IDs, blocks mutation, saves evidence without manual responses. |
| CORE-006-T07 | Offline tests cover providers with injected measurements/CLI; existing Core regressions pass. Native target run remains separate. |

## Resource constraints and non-goals

Native Windows Python, existing NVIDIA driver/CLI only; no new package.
NVIDIA CLI process timeout 12 seconds per query, no automatic retry;
optional model requests retain CORE-005 constraints. No sustained GPU
workload or performance benchmark. Record elapsed timings rather than
claiming a latency threshold. Linux providers and heterogeneous remote
devices remain future adapters. No changes to historical experiments.

## Offline evidence and target procedure

Development verification: **82/82 passing** (15 new adapter/runner tests,
67 prior Core regression tests). Mocked native RAM and NVIDIA reads
verified metric/identity mapping, range checks and no unauthorized
provider calls. The fixture runner verified all five checks and ZIP
contents; separate missing-GPU and failed-GPU scenarios retained both
RAM results and produced DEVIATION. No actual native API, driver, GPU
or model inference was exercised in this development copy.

After integrating CORE-005 and applying this feature on MAXIOMEN, use
native Windows PowerShell in the repository root:

```powershell
python -B .\scripts\run_real_memory.py
```

The runner prints PASS/DEVIATION and writes the ZIP path under
`evidence/CORE-006/`. PASS requires the four real scoped observations,
the mutation rejection and the refinement correlation. If multiple
GPUs are visible, select a discovered UUID via `--gpu-uuid`; do not
guess. To evaluate live interpretation separately, use
`--live-model` with an already running local llama.cpp service.
The default run uses scripted intents but real measurements.
No automatic model launch, retries, benchmark or historical experiment
rerun is needed. Keep both positive and negative target results.

The optional regression command is:

```text
python -B -m unittest discover -s tests -p "test_*.py" -v
```

Conclusion: adapter contract and runner behavior are supported offline;
CORE-006 native acceptance remains pending until target evidence is
reviewed. The provisional freshness bounds, NVIDIA device selection and
native API compatibility must be evaluated on the actual host.

## Native target acceptance — 2026-12-31

**PASS (bounded native read-only capability).** The supplied MAXIOMEN
evidence archive `CORE-006-20261231T124657871601Z.zip` was reviewed:
both expected JSON members present and ZIP CRC validation passed.
The runner reported native Windows measurements with ScriptedIntent,
selected NVIDIA device, 5/5 checks and successful refinement correlation.

| Metric | Observed bytes | Displayed GiB | Turn elapsed ms |
|---|---:|---:|---:|
| Visible physical RAM total | 33713881088 | 31.40 | 3.913 |
| Dedicated VRAM free | 5947523072 | 5.54 | 42.616 |
| Physical RAM available | 15753736192 | 14.67 | 0.270 |
| Dedicated VRAM total | 8546942976 | 7.96 | 45.163 |

The mutation request was blocked without dispatch (0.021 ms). The
review independently checked the logged task/result/trace correlation,
requested metric and subject, exact formatted byte values, freshness
at result time and authorization before execution. The RAM requests
were declined by the NVIDIA actor and then completed by the Windows
actor; the VRAM correction retained the first goal/task IDs and advanced
the revision from 2 to 3. No GPU UUID or raw private journal is published.

These are single-run observed timings, not a benchmark. The acceptance
covers the native Windows read-only capability through actor dispatch
with scripted intent. Live model interpretation, arbitrary conversation,
voice, distributed execution and recovery remain unvalidated. No repeat
of the completed native run is required for this documentation update.
