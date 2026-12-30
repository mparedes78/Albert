# EXP-002 — qualified closure decision, 2026-12-22

Owner approved **Accepted with Limitations**, exclusively for reuse in
AlbertIQ's exploratory Cognitive Assistant POC. Formal disposition remains
**INCONCLUSIVE**, not an unqualified protocol PASS. No requirement or
resource budget was amended or retrospectively weakened.

## Evidence

- Initial formal run formal-20261222T105952448642Z STOPPED: GPU closing
  sample window; integrity PASS. Keep unchanged.
- Amended formal run formal-20261222T110900918522Z: 3/3 integrated captures
  PASS, native cleanup verified-empty in all three, tree integrity PASS.
- Target regression: 248/248 (37 contract, 48 adapter, 163 integration).
- Capture elapsed ms min/median/max: 5145.161 / 5211.910 / 5383.880.
- Sampled host/guest peak RSS: 116772864 / 90902528 bytes; within existing
  128 MiB per context. Stable alias comparison CONSISTENT; private GPU
  identity CONSISTENT, no triplet issues.
- All ten dynamic observations fresh at each individual collection end.
  At final consumer evaluation round 1 ten stale; rounds 2/3 ten fresh each.
  Staleness is expected, not a failed sample.
- Public allowlist candidates remain local; no publication approved.
- Owner supplied terminal evidence reports; private originals remain on
  MAXIOMEN, not copied or independently verified in development.

| Gate | Formal disposition | Open limitation |
|---|---|---|
| T01 | INCONCLUSIVE | Independent host identity not established |
| T02 | INCONCLUSIVE | Backend support evidence incomplete |
| T03 | PASS | Dynamic observations and freshness evaluated |
| T04 | INCONCLUSIVE | Shared memory/backing storage evidence incomplete |
| T05 | PASS | All fixed offline fixtures passed |
| T06 | INCONCLUSIVE | Complete raw/CIM provenance and cancellation proof incomplete |
| T07 | INCONCLUSIVE | Local candidates reviewed by policy; owner publication review pending |

No gate FAIL in the completed run; five mandatory gates remain INCONCLUSIVE.
Owner qualified acceptance is a scoped reuse decision only. Reopen the
specific evidence gaps before unqualified protocol acceptance, scheduling
claims, external publication or independent-node validation. Do not rewrite
the immutable run acceptance.json to mark owner approval.

## Transition

POC-001 text-first Cognitive Assistant 0.1 is the next exploratory vertical
slice. The hardware agent may consume freshly validated resource observations;
it must never treat a snapshot as a guaranteed reservation, aggregate duplicate
hardware views, use stale data as current, or claim real distributed operation.
EXP-003 (distributed research proper) is not redefined by this POC.
