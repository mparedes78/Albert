# RES-001.14-E01-M02 — Task sufficiency and semantic progress

Status: retrospective offline measurement complete, 2026-12-31.
This builds on M01, validated by matching the MAXIOMEN evidence
E01-M01-20261231T223107624530Z.zip to the local source hashes and P1
aggregates. No additional inference, provider calls or Core changes.

## Objective and method

Distinguish initial task definition from interpretation errors, and
binary goal completion from componentwise intermediate progress. Do
not equate an underspecified input with actor failure or treat model
self-confidence as sufficiency.

A rubric describes the five dimensions of the single-objective P1
memory domain:

1. Objective: single permitted memory observation; multiple distinct
   observations are outside the one-objective experiment.
2. Scope: target explicit, inherited from a known prior, missing,
   conflicting, or unknown.
3. Requirements: measure (total or available) with the same statuses.
4. Restrictions: fixed read-only contract, or explicit/missing/unknown.
5. Acceptance rule: fixed independent observation oracle contract, or
   explicit/missing/unknown.

Input sufficient iff the objective is single, target and measure are
explicit or validly inherited, and constraints and acceptance rule
are available. A known missing/conflicting required dimension is
insufficient; otherwise unknown remains unknown. This is a hard-slot
rubric for the current capability, not a universal sufficiency score.
A program contract can supply constraints and a verification rule
without the requester repeating them. It cannot supply the hidden
target or measure of an ambiguous request.

The 24 initial labels in sufficiency_v1.py are a retrospective
single-analyst rubric of the visible utterance and seeded prior; not
blinded to earlier results, not independently double-annotated, and
not tuned for model performance. A future blinded evaluation should
review disagreements and validate the rubric on novel task domains.

## Semantic progress

For each sufficiently specified initial or scripted clarification
request, evaluate independently the expected operation, target and
measure. Operation is new without context and refine for the known
correction context; resolve an unspecified slot from the prior only
for a refine. The hidden reference preference is not scored against
the initial ambiguous/underspecified request; a preventive question
without a model call is also unscored. The first clarification in
those cases establishes a semantic baseline, not a measured gain.

For scorable turns define the diagnostic vector
v(k) = (I(operation correct), I(target correct), I(measure correct)).
No scalar utility weights. Adjacent scorable vectors:
- Improved: at least one component becomes correct, none becomes wrong.
- Regressed: at least one becomes wrong, none becomes correct.
- Mixed: gains and losses.
- Unchanged: identical component correctness vector.

Unscored pairs remain unknown, not unchanged. Unchanged incorrect
vectors operationalize non-progress only in these measured dimensions,
not an inference about cognition or all possible partial progress.
Context and expected operation are recorded per turn. All actual final
goal completion, authorization and cost accounting remain separate in
M01. Compare paired occurrences within each trial; occurrences across
arms are not independent samples.

## Acceptance and results

Nine offline rubric/vector tests passed. M01 historical reconciliation
passed. Both policies contain all 24 eligible trials, 12 initial
sufficient and 12 insufficient under this rubric. Retain all outcomes
in P_A; excluded diagnostic turns do not reduce its denominator.

| Measure | Direct-first | Clarify-first |
|---|---:|---:|
| Sufficient objectives completed at k=0 | 4/12 | 4/12 |
| Sufficient objectives completed by k=2 | 6/12 | 6/12 |
| Insufficient objectives completed by k=2 | 4/12 | 3/12 |
| Initial sufficient operation correct | 8/12 | 8/12 |
| Initial sufficient target correct | 8/12 | 8/12 |
| Initial sufficient measure correct | 10/12 | 10/12 |
| First exchange comparable vectors improved | 3/8 | 3/8 |
| First exchange comparable vectors unchanged | 5/8 | 5/8 |
| Second exchange comparable vectors improved | 0/14 | 0/15 |
| Second exchange comparable vectors unchanged | 14/14 | 15/15 |
| Second exchange newly verified objectives | 0 | 0 |

Operation accuracy did not improve in any comparable pair. The
second exchange produced no observed gains or regressions in the
measured vector across 29 policy-trial occurrences, not 29 independent
objectives. Clear tasks still failed completion in 6/12 cases per arm.
These results establish that the current model/prompt configuration
has semantic limitations even after the input is sufficient according
to this rubric. They do not establish whether the limitations are
caused by the prompt, model size, or any other particular factor.

## Year-end milestone

Precision at A is now an implemented, tested and reproducible
measurement of cumulative objective completion, direct risk,
clarification recovery, marginal yield and per-objective cost.
M02 provides a first operational input sufficiency rubric and a
diagnostic progress vector; these are preliminary, domain-specific.
Do not claim a calibrated confidence threshold, generalized autonomy,
learning across tasks, or technology superiority.

Next: finish P2 prompt isolation if still pending; pre-register a new
balanced evaluation corpus, label sufficiency independently, compare
models with fixed configuration and cost budget in E02. No Core
integration until the owner and collaborator agree on results.

Run: Windows PowerShell at repository root, Python standard library,
existing P1 ZIP. No services, GPU or cleanup required. Evidence:
evidence/RES-001.14-E01/E01-M02-<UTC>.zip. Maximum live requests: zero.
