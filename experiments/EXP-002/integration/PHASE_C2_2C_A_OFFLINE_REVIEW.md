# EXP-002 — C2.2C-A: offline formal-runner review primitives

## Objective and hypothesis

Reuse the existing contract validator and C2.2B capture design to rehearse the
three-snapshot protocol and evaluate comparable observations without access to
real providers. Hypothesis: a minimal, deterministic review layer distinguishes
stable graph/static differences from ordinary dynamic changes and retains
freshness at the actual consumer evaluation time.

## Naming and boundary

C2.2C is the existing implementation milestone for formal orchestration; C2.3
remains formal execution, subject to separate owner authorization. This is the
A substep of C2.2C, not a runnable formal collector. No CLI or live-provider
callback is supplied. The rehearsal only injects synthetic callbacks and clocks.
All seven gate dispositions remain NOT RUN, even if fixtures pass.

## Architecture and implementation

- Reuse the Phase A schema and semantic validator and C1 required-field checks.
- Check exactly three valid snapshots, unique run-local snapshot IDs, sequential
  UTC collection windows separated by at least 10 seconds and per-snapshot
  serialized size/collection-window limits.
- Compare graph aliases and static observations by subject, provider, metric,
  scope and unit. Dynamic readings are not expected to be identical.
- Report unknown dynamic observations separately and evaluate known dynamic
  observations at individual collection end and the supplied UTC consumer time,
  including the exact freshness boundary. Never substitute historical readings.
- Rehearse three sequential fixture callbacks, waiting ten simulated seconds
  after each completed callback; stop on the first error, non-pass, invalid
  time/size or budget breach; record attempt list without automatic retries.
- Observe synthetic elapsed time and aggregate evidence size. This is not
  enforcement of real deadline, bounded writes, or process cancellation.
- Alias equality is necessary, not independent proof of physical identity.
  A full physical identity/budget/evidence audit is still required.

## Acceptance and review results

18 new offline tests; 37 contract, 48 adapters, 105 integration = 190/190
development tests. See C2_2C_A_OFFLINE_TEST_RESULTS.txt. Target regression
pending. Diagnostic C2.2B result separately recorded in PHASE_C2_2B_TARGET_RESULT.md.

Cases: expected three rounds, duplicate IDs, overlapping capture windows,
static difference, allowed dynamic difference, unknown constraint, invalid
and oversized snapshot, stale previous snapshot, freshness boundary, rejected
premature evaluation, successful schedule, failure without retry, aggregate
evidence budget, observed time violation, short interval, callback error.

## Resource and scope

Only existing Python standard library and contract dependency. No changes
to C2.2B provider implementation, schema, reserve budgets or OS settings.
No external calls, actual sleeping or live GPU access in the new fixture suite.
Limits unchanged: 60 seconds per collection, 15 seconds per invocation including
cleanup, 128 MiB sampled RSS per context, 1 MiB snapshot, 30 MiB experiment
evidence, existing reserve minima, <=1 second sampling where feasible.
Development fixture timing is not target resource measurement.

## Next implementation checkpoints (not delivered here)

1. Capture exact provider executable/source versions and privately retained,
   bounded allowlisted source extracts with resolvable evidence references.
   Record real source timing and hashes; unknown provenance is not a pass.
2. Confirm stable physical device identity between captures using private
   evidence, and review cancellation/ownership, whole-capture guard boundaries,
   and bounded evidence accounting including partial/failed attempts.
3. Implement schema-preserving allowlist public export and privacy tests/review.
4. Integrate formal T01–T07 evaluators with explicit PASS/FAIL/INCONCLUSIVE/
   NOT RUN rationales and a sealed run directory, plus actual resource accounting.
5. Obtain separate owner authorization for C2.3 live formal execution.

Formal gates: NOT RUN. No EXP-001 change.
