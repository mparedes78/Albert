# CORE-006-R1 — Precision at A: clarification recovery

Date: 2026-12-31. Baseline: CORE-006 native acceptance.

## Observed deviation

Live model/native Windows run `CORE-006-20261231T204750997933Z.zip`:
4/5 end-to-end checks passed, including refinement of the first question
and the mutation guard. The third question asked for available RAM;
the model returned a new VRAM-available intent. The native NVIDIA
reading (2.71 GiB) was valid for that wrong intent. The log independently
verified authorization before execution, trace correlation, freshness
and deterministic rendering. Initial model interpretation was 3/4;
the separate deterministic mutation guard passed 1/1. The run remains
DEVIATION; the native scripted acceptance remains PASS.

## Hypothesis and agreed scope

Precision at A evaluates the completion of the objective through
clarification cycles, not a requirement for perfect first interpretation.
The requester can explicitly refine an incorrect answer. Do not change
the model, prompt, policy or runtime. Evaluate correction with at most
two clarification turns per case. Maintain the original goal and task
identity and advance revision; a correct answer under a new goal is a
correlation deviation, not full recovery.

## Test plan and acceptance criteria

Use separate sessions. Reproduce a wrong initial intent through an
explicit scripted seed, with the same real provider and authorization
path as the live runner. R1-T01 reproduces the observed third-turn intent;
T02 and T03 deliberately seed analogous wrong intents. The setup is not
an independent live interpretation trial and is excluded from scoring.
No successful historical acceptance check is rerun as a test.

| Case | Incorrect seed | Intended metric | Clarification |
|---|---|---|---|
| R1-T01 | VRAM available | RAM available | Explicit RAM correction |
| R1-T02 | RAM available | VRAM available | Explicit graphics-memory correction |
| R1-T03 | RAM available | RAM total | Explicit measure correction |

The seed must produce a valid observation of the wrong metric. Each
scored turn uses the existing live llama.cpp interpreter and real
providers. A recovered case must return the expected subject/metric,
a fresh observation, a correctly rendered byte value, an allowed
execution trace and the same goal/task with increased revision.
Stop a case after full recovery or two clarification attempts.

Record per-case first-clarification recovery and bounded two-clarification
recovery separately. A correct metric with a lost goal is not scored
as full recovery. Retain every response, intent, stage and elapsed time;
mark seeds explicitly. Report the original 3/4 initial precision
separately from recovery rates. Overall PASS requires 3/3 recovered
within two clarifications. No empirical result is claimed before
target evidence.

## Resources and limitations

Three independent sessions, at most nine read-only dispatch turns,
at most six live inference calls; no model launch within the runner,
no additional dependencies. Fixture tests validate scoring and evidence
without hardware or inference. Native execution uses the same Windows
and GPU adapters; this is not a benchmark or general semantic accuracy
claim. Preserve results even if recovery fails. No private UUID is
published.

## Development verification

Five targeted offline tests passed: first-cycle recovery, second-cycle
recovery, lost-goal detection, bounded non-recovery and failed setup.
Only the new harness was tested; the previously accepted Core runtime
and model adapter were not modified or retested.

Run from native Windows PowerShell at `C:\AlbertIQ` after starting
and verifying the previously recorded llama.cpp b13368 Qwen service:

```powershell
python -B .\scripts\run_refinement_validation.py
```

Evidence: `C:\AlbertIQ\evidence\CORE-006\CORE-006-R1-*.zip`.
The archive includes the three complete case journals and summary.
Target recovery evidence is pending.


## Native clarification acceptance - 2026-12-31

PASS: 3/3 recoveries on the first clarification.
Evidence: CORE-006-R1-20261231T205718593388Z.zip.

| Case | Result | Elapsed ms |
|---|---|---:|
| R1-T01 | RAM available: 15.51 GiB | 391.205 |
| R1-T02 | Dedicated VRAM available: 2.55 GiB | 352.129 |
| R1-T03 | Visible RAM total: 31.40 GiB | 349.090 |

All goal/task identities were preserved.
Authorization, freshness and revision advancement verified.
Mean clarification elapsed time: 364.141 ms.
Controlled wrong-intent seeds; live model and native providers.
Original initial interpretation result remains 3/4.
No pooled accuracy or general autonomy claim.
