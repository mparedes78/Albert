# EXP-002 — C2.2C-C2 consolidated runner readiness review

## Objective

Complete the sequential collection and offline evaluation path using the
existing tested capture primitives. Preserve the approved EXP-002 protocol
and resource budgets. Do not install more tools or introduce a new service.
C2.3 actual formal execution requires separate explicit owner authorization.

## Implementation

- Fixed local target, no model or hardware stress, exact three attempts at
  most, 10 seconds after each completed attempt, no retries. Any stopped,
  interrupted or failed round prevents further collection.
- Existing C2.2B-R2 capture with private extracts and selected CLI versions;
  direct invocation in the same Linux process avoids a second resident
  coordinator. Each round has independently sealed private evidence and
  a locally withheld public-review candidate.
- Native Windows Job Object lifecycle, WSL and GPU guards remain unchanged;
  wrapper checks elapsed wall clock, available guest RAM and disk before
  starting each round. The wrapper does not independently preempt blocking
  API calls or prove Windows cleanup following interrupted WSL interop.
- Run the three fixed offline fixture suites first within 60 seconds
  aggregate; bounded command output and individual 15-second timeout.
- Consolidate tree integrity checks, exact source/schema/protocol/fixture
  file hashes, per-round status, comparison and consumer freshness,
  resource summaries and gate results into a private run directory under
  `~/AlbertIQ/evidence/EXP-002/formal/`. Each file <=1 MiB, aggregate
  <=30 MiB; conservative pre-round evidence reserve. Seal the complete
  directory tree and verify it before reporting integrity PASS.
- No export: public candidates remain owner-only local files.

## Gate evaluation and limitations

T03 may pass if three valid snapshots satisfy dynamic evidence and freshness
evaluation. T05 may pass if all fixed fixture suites pass. T01, T02, T04,
T06 and T07 conservatively remain INCONCLUSIVE on successful collection
because independent host-identity assurance, explicit backend-status
evidence, shared-memory/storage backing, complete provider/source/cancellation
provenance and owner privacy review remain incomplete. Any failed check
or missing mandatory capture prevents unqualified acceptance. No PASS is
given based solely on the number of tests or the diagnostic result.

Exact binary hashes and internal CIM version, full raw evidence, stable
aliases across public candidates, and complete forced-cancellation proof
remain open. Sampling and elapsed checks are not hard preemptive deadlines
for every native API or continuous proof. In particular, cancellation
through WSL is not evidence of cleanup of Windows jobs. Interrupted runs
must not be retried automatically. Owner review of this limitation is a
prerequisite to live execution. No formal run was performed during development.

## Acceptance tests

C2.2C-C1-R1 target: 230/230 and local candidate integrity PASS.
C2.2C-C2: 13 new offline tests; 243/243 development
(37 contract + 48 adapters + 158 integration). Tested injected sequential
timing, stop/no retry, deadline observation, interval violations, interruption,
reserve stop, tree tamper/unlisted evidence, conservative gate disposition
and CLI authorization. The actual fixture-suite command also passed in development.
Target regression and no-hardware review-only invocation pending.

Before formal authorization, run:
```bash
PYTHONDONTWRITEBYTECODE=1 python3 formal_runner.py --review-only
```
This only displays the proposed execution plan, not hardware readiness or
authorization. After separate owner authorization, live execution requires
`--execute --authorize EXP-002`. A completed INCONCLUSIVE run exits 2;
STOPPED/FAIL exits 1. A separate owner decision is required for qualified
acceptance or any amendment/rerun. No EXP-001 change.
