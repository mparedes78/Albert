# RES-001.14-E01-P0 — Exploratory synthetic pilot result

Date: 2026-12-31. Status: measurement-accounting PASS; not a model experiment.

## Observed pilot output

The predeclared twelve-scenario fixture was evaluated deterministically.
Four targeted unit tests passed. No model, network, physical GPU, RAM
measurement or external dependency was used.

| Threshold | P_A(0) | P_A(1) | Direct coverage | Direct risk | Questions | Executions |
|---:|---:|---:|---:|---:|---:|---:|
| 0.00 | 6/12 | 10/12 | 10/12 | 4/10 | 6 | 14 |
| 0.50 | 5/12 | 10/12 | 8/12 | 3/8 | 7 | 13 |
| 0.75 | 3/12 | 9/12 | 5/12 | 2/5 | 9 | 11 |
| 0.90 | 2/12 | 9/12 | 3/12 | 1/3 | 10 | 10 |
| 1.00 | 0/12 | 9/12 | 0/12 | undefined | 12 | 9 |

All policies retained the denominator, hard required-slot precondition
and one-question limit. These are simulated counts, not measured
latency or token savings. A stipulated oracle prevents a further
execution when clarification cannot yield a valid result; real models
may instead make another incorrect attempt, which must be counted.

## Interpretation

In this fixture, 0.50 retains the same final completion as 0.00 with
one fewer execution but one additional clarification. Which is
preferable depends on the relative costs and consequences. The 0.75
threshold has higher conditional direct risk than 0.50 despite lower
coverage, showing why an uncalibrated sufficiency score does not
guarantee lower risk. At 1.00 all direct executions are deferred and
conditional risk is undefined, not zero.

Always asking loses a result that a direct attempt in this fixture
would have completed. This is a property of the stipulated fixture,
not a real-user or real-model conclusion. No optimal threshold is
selected.

## Previous empirical evidence (separate cohorts)

- CORE-006 live model/native Windows: 3/4 initial interpretations,
  4/5 end-to-end checks, mutation guard 1/1.
- CORE-006-R1: 3/3 controlled wrong-intent setups recovered on the
  first live clarification; original goal/task identities preserved.
  Mean clarification elapsed time approximately 364 ms.
- These are different cohorts: no valid pooled cumulative P_A(1)
  can be inferred.

## Reproduction

From native Windows PowerShell in the repository root (no WSL, model
service or hardware probe is required):

```powershell
cd C:\AlbertIQ\research\RES-001\RES-001.14-E01
python -B -m unittest -v test_pilot
python -B .\pilot.py
```

Evidence path printed by the runner:
`C:\AlbertIQ\evidence\RES-001.14-E01\<UTC timestamp>.json`.
No services need shutdown. Unit tests and pilot were already executed
in development; a target rerun is not required for this methods-only
result.

## Decision

Retain the metric definitions as candidates, not Core contracts.
Review P1 corpus and oracle before collecting real paired data.
Do not select an autonomy threshold, claim model performance or
integrate the policy until the owner and researcher agree.
