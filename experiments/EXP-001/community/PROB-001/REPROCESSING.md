# Reprocessing record — PROB-002

After run 20261220T215158591697Z, the original parser incorrectly classified every completed process (15) as INVALID because it expected backend; actual output used backends. Three 16-thread controls were genuine bounded timeouts (124). The operator created run_ab_v2.py with the single schema lookup correction, verified the original script hash against manifest.json and reprocessed raw stdout.jsonl/stderr.log offline. No new inference executed. Reprocessed directory: 20261220T215158591697Z-reprocessed-v2. Both local SHA256SUMS checks returned PASS. Original evidence retained.

Exact code correction:

```diff
-    if str(r["backend"]).upper() != "CPU":
+    if str(r.get("backends", r.get("backend", ""))).upper() != "CPU":
```

New regression test uses the relevant fields from actual b13368 output and verifies CPU acceptance and CUDA rejection. Original runtime script remains immutable for manifest provenance; v2 is a separately versioned correction. See PROB-002 in docs/problems and the operator-transcribed evidence summary. The 9 unit tests were executed in the document assembly environment; the physical run occurred on MAXIOMEN only.

Future diagnostic runs (not needed for this report) must validate a short actual JSONL sample first and require owner review. No automatic early-stop change was made in v2, beyond the isolated schema correction.
