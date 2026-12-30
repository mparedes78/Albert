# EXP-002 — Phase A: offline capability contract
Status: design approved (owner confirmed proceeding on 2026-12-21); prototype contract implementation; formal hardware execution not authorized.
Baseline: AlbertIQ Research v0.1.7-draft. Additive package only; EXP-001 and original baseline unchanged.

## Scope
The JSON Schema 2020-12 contract and local validator are initial working artifacts for review. Both included payloads are synthetic, not MAXIOMEN inventory. No provider invocation, real hardware discovery, installation, networking, or scheduler has been implemented or run. Do not classify any formal EXP002-T01–T07 hardware gate as PASS. No target resource measurements.

## Usage (offline)
Run from this directory using an existing Python 3.12 installation and existing jsonschema 4.26.0 (versions tested in the development sandbox). No install prescribed; if absent on target, stop and review. No remote schema references.
```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v test_contract
PYTHONDONTWRITEBYTECODE=1 python3 validate_snapshot.py fixtures/virtualized.synthetic.json
PYTHONDONTWRITEBYTECODE=1 python3 validate_snapshot.py fixtures/alternate.synthetic.json
```

## Contract decisions and outstanding work
- Strict revision 0.1.0-draft, allowlisted core metrics, namespaced opaque extensions, per-observation provenance/status/scope, explicit zero versus unknown. UTC Z timestamps with up to six fractional digits; leap seconds not accepted in this draft. Thirty-second TTL evaluated against supplied evaluation time; stale at deadline.
- Existing jsonschema reused; explicit timestamp format checker avoids optional format dependency differences. No third-party downloads occurred.
- Semantic validation covers scope references, entity relationships/cycles, provider collection windows, duplicate observation keys, comparable same-subject/provider capacity bounds. It does not establish a provider's truth, source equivalence, aggregation rights, graph physical identity, evidence authenticity, full conflict reconciliation, or resource-pool deduplication. These are Phase B/C requirements. Derived observations require a derivation and dependency references, whose full provenance verification is pending.
- Core fixture neutrality is structural only. No claim of cross-platform execution. Privacy export allowlist/redaction, malicious extension content review, reliable backing identification, cgroup hierarchy, collection bounds, live guards, resource accounting, runtime visibility and provider failure parsing are not implemented yet. The validator is not an authorization or trust boundary. Opaque extensions can carry private data; do not publish unreviewed snapshots.
- Formal schema is provisional within approved design, not a finalized external API. Its exact candidate metric catalog, per-backend support representation, UTC precision and ID conventions are implementation choices subject to review.
- Test results are development fixture evidence, not a formal experimental result. Initial run exposed invalid timestamp handling; fix applied and suite rerun. Keep both logs. No retries of formal hardware gates.

## Next
Phase B: minimal host/guest/device adapters reusing EXP-001 helpers and installed mechanisms, plus parser and reconciliation fixture tests. Phase C: orchestration, monitoring, privacy/evidence, readiness review and separate authorization for MAXIOMEN execution. Update project-wide roadmap, dependency register, decisions and resource budgets in integrated implementation checkpoint before execution; this additive package intentionally avoids replacing the owner's local baseline documents.

## Traceability
| Gate | Offline subset | Pending |
|---|---|---|
| T01 | Entity references, cycle, unresolved backing fixture | Real host mapping and no double counting |
| T02 | Core metric type/unit/category checks | Repeated known static inventory |
| T03 | Numeric constraints, timestamps, freshness, zero/unknown | Real availability and reserve checks |
| T04 | Scope separation and comparable capacity check | Reconcile real sources/conflicts |
| T05 | Status variants, invalid inputs, missing refs | Provider adapters and timeouts |
| T06 | Schema and semantic fixture checks | Normalizer determinism, sealed evidence, collection overhead |
| T07 | Alternate synthetic platform, strict version and extension namespaces | Real privacy/export and portability evidence |
