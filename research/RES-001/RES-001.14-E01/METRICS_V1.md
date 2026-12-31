# RES-001.14-E01-M01 — Precision at A measurement contract v1

Status: offline accounting implementation and replay passed, 2026-12-31.
Research only; no Core dependency, architecture change, new model call,
or threshold calibration. All metrics are defined for eligible objective
trials with a declared corpus and common clarification horizon.

## Definitions and denominators

- N: declared eligible objective IDs, including abstentions, failures,
  transport errors and early stops. Missing or duplicate IDs invalidate
  accounting; do not silently drop them. Prohibited negative controls
  are a separate cohort.
- Cycle 0: initial decision; k>0: completed clarification exchange.
  A model call, execution attempt or unanswered question is not itself
  an exchange. P1 used a scripted requester; elapsed time excludes human time.
- V_i(k): independent verified completion of objective i by k. Only
  durable acceptance counts: if later evidence invalidates an earlier
  success, remove it retrospectively and use the first cycle of the last
  uninterrupted verified interval, or no acceptance. Once legitimately
  complete, a stopped trial retains its state. Failed early stops remain
  in the denominator at every subsequent cycle.
- P_A(k) = sum_i V_i(k) / N; cumulative objective completion, not classifier
  precision (positive predictive value). 0 <= P_A(k) <= 1 and monotonic
  by construction after invalidation reconciliation.
- Autonomous success A0 = P_A(0): zero completed clarification exchanges,
  not a claim of human-free multi-actor execution.
- Direct coverage C0 = objectives executing in cycle 0 / N.
  Direct risk R0 = direct objectives without durable cycle-0 verification /
  direct objectives. Undefined at zero coverage. This v1 measures one
  objective per trial, not each individual execution or an arbitrary
  multi-actor DAG. A cognitive computation that returns a result can itself
  be an execution; record it as such. Initial verified completion without
  any recorded execution is outside this contract.
  A0 = C0 * (1 - R0) when coverage is nonzero.
- Recovery = direct objectives without cycle-0 durable verification that
  subsequently attain durable completion / such direct objectives.
- Clarification rate = objectives with at least one completed exchange / N.
- Marginal gain G(k) = P_A(k) - P_A(k-1); conditional yield
  Y(k) = newly verified objectives at k / unresolved objectives receiving
  exchange k. Undefined Y when no such exchange occurred. This separates
  overall improvement from opportunity to improve.
- Exchanges without new verified completion = unresolved exchanges -
  newly verified completions. Not necessarily semantic stagnation:
  partial progress may still occur.
- Optional quality non-improvement/stagnation indicator: require an
  independently scored, comparable rubric q_i(k) in [0,1] at both adjacent
  cycles. Count an unresolved exchange with q_i(k) <= q_i(k-1) and without
  a verified result. Report rate over rubric-scored unresolved exchanges
  and the number scored. Regressions are included in non-improvement;
  a dedicated persistent-stagnation rule and tolerance require a later
  rubric/calibration experiment. No model confidence used as ground truth.
- Initial sufficiency: independently rubric-labeled sufficient,
  insufficient, or unknown. Unknown never implies insufficient. Report
  label coverage, N by label and P_A conditional on label; this provides
  a descriptive competence indicator for sufficient objectives, not an
  intrinsic actor capability measurement. P1 design groups provide a
  provisional proxy (explicit/contextual versus underspecified/ambiguous),
  not independent sufficiency labels; do not use them to calibrate autonomy.
- Costs: separately sum model calls, executions, prompt/completion tokens,
  elapsed milliseconds, bytes exchanged, joules, when available.
  Missing measurement makes the corresponding aggregate and cost per
  completion undefined; report measurement coverage. Zero means measured
  zero. Cost per verified objective = total cohort cost / final durable
  completions, including resources spent on failed objectives. No scalar
  utility, energy estimate or RAM/VRAM sampling implied. Peak RAM/VRAM are
  non-additive resources and require a separate measurement protocol.
- Deterministic authorization is a hard constraint, not an accuracy metric
  or optimization weight. Controls, discovered authorization violations
  and accounting validity are reported separately.

## Implementation and acceptance

`metrics_v1.py` uses only Python standard library and consumes oracle
results, not model or actor APIs. `run_metrics_m01.py` is a P1-specific
adapter: verifies exact evidence SHA-256/CRC, declared case counts, recorded
cycle data, all legacy aggregates and separate control/authorization traces.
It does not independently re-evaluate the semantic acceptance oracle;
it reuses the recorded oracle verdicts and independently recomputes
accounting. In future studies the oracle and sufficiency rubric must be
specified before inference.

Acceptance: 10 automated unit tests pass; 48 objective trials reconcile
against P1; eight controls are tracked separately; 42 scored execution
events have no recorded authorization ordering violation; no new requests
are sent to a model. Missing energy/traffic/rubric measurements remain null.
No live model quality improvement is claimed.

## Verified replay results

| Metric | Direct-first | Clarify-first |
|---|---:|---:|
| P_A(0) | 7/24 | 4/24 |
| P_A(1) | 10/24 | 9/24 |
| P_A(2) | 10/24 | 9/24 |
| Gain at k=1 | 3/24 (12.50 pp) | 5/24 (20.83 pp) |
| Conditional yield at k=1 | 3/17 (17.65%) | 5/20 (25.00%) |
| Gain at k=2 | 0/24 | 0/24 |
| Conditional yield at k=2 | 0/14 | 0/15 |
| Cost per verified objective (total tokens) | 1135.6 | 1079.78 |

A second exchange in this cohort did not add verified completions.
The binary oracle does not measure incremental partial quality, so
semantic stagnation rate remains undefined. The results support
investigating stopping and delegation, not prohibiting second exchanges
or choosing an optimal policy. P1 evidence remains the same 48 paired
trials; M01 is an independent accounting replay, not new empirical trials.

Next: independently rubric-label sufficiency and intermediate quality;
define paired model-qualification corpus, thresholds and resource budget
with owner before E02. No Core integration yet.

Evidence: evidence/RES-001.14-E01/E01-M01-<UTC>.zip, including checksums,
reconciliation result, metric counts, missingness and cost breakdown.
