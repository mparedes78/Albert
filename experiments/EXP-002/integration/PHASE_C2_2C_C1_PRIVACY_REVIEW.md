# EXP-002 — C2.2C-C1 local privacy projection

## Objective and hypothesis

Produce a schema-valid, conservative local public-review candidate from a
previously sealed successful private integrated diagnostic. The candidate omits
unreviewed free text and identifiers by construction. Publication is a separate
owner decision. This is a component towards T07, not a formal gate result.

## Architecture and requirements

- No provider invocation, live capture, external service, network or upload.
- Input only an existing C2 diagnostic ID from the fixed Linux evidence root.
  Verify owner-only permissions, bounded file sizes, exact file set, SHA-256
  seal, diagnostic PASS and private source replay before projection.
- Rebuild the entire output with fixed schema keys; replace original node,
  snapshot, entity, provider and evidence IDs with local opaque aliases and
  preserve graph relations. These aliases are single-candidate only, not
  cross-candidate stable identity assertions.
- Preserve typed numeric observations and narrowly enumerated safe labels
  (including the already disclosed target GPU model). Withhold other string
  values, arbitrary lists (including CPU feature lists), provider versions and
  source metadata; represent withheld known values as unknown with explicit
  privacy-value-withheld reason. Preserve permitted unknown reasons; replace
  unreviewed ones. Do not silently truncate a list or fabricate values.
- Arbitrary derived observations require separate policy review; fail closed.
  Drop all input extensions and add only the fixed candidate marker.
- Independently audit the candidate against the policy and original schema/
  semantic validator. Save it with owner-only permissions in a separate sealed
  privacy-review directory; never modify original evidence. Review summary
  prints counters only, not actual data. No automatic public export.

## Acceptance tests

C2.2C-B2 target regression and diagnostic passed (215/215; see
PHASE_C2_2C_B2_TARGET_RESULT.md). C2.2C-C1 adds fourteen offline tests:
229/229 development tests (37 contract, 48 adapters, 144 integration).
Cases: schema validity, input preservation, representative sensitive text
withholding, source metadata removal, alias replacement, numeric and explicit
label retention, reason handling, feature-list withholding, rejection of
unknown derived provenance, reference mismatch, altered candidate version/value,
alternate platform, sealed local review and tamper refusal, invalid run ID.
Target regression and local candidate review pending.

## Run locally

From integration directory:
```bash
PYTHONDONTWRITEBYTECODE=1 python3 public_projection.py \
  --review-diagnostic c2-integrated-20261222T063358336473Z
```

Expected: LOCAL-CANDIDATE-ONLY; owner_publication_approval PENDING;
Candidate integrity PASS. Original evidence stays private. Review output
and candidate must not be uploaded without explicit owner review.

## Limits and next steps

Conservative allowlist is not a proof of anonymity: exact timestamps,
hardware capabilities and numeric counters can form a fingerprint. The policy
does not handle covert encoding or adversarial numeric data, and is not a
general anonymizer. Free-text software versions, model labels outside the
literal approved set, ISA lists and arbitrary workload classes are withheld.
This candidate is not a full formal snapshot and cannot satisfy private
inventory acceptance by itself. The owner must approve any publication and
which additional metrics/labels can be disclosed. No claim of T07 PASS.

Provider raw-source completeness, exact CIM provider provenance/executable
hashes where available, whole-experiment budget/cancellation, stable backing
and T01–T07 formal evaluation remain open. No budget or schema change.
Formal gates: NOT RUN.
