# PROB-002 — AlbertIQ automation JSONL schema mismatch

**Date:** 2026-12-20 | **Scope:** EXP-001-COMM-001 runner; internal automation defect, not llama.cpp inference bug.  
**Status:** CORRECTED — offline reprocessing recovered 15/15 completed trials; three real timeout outcomes unchanged. Regression-covered in the v2 runner.

## Problem and evidence

The original run_ab.py parser expected the singular backend JSON property. The actual pinned b13368 output uses backends. Python raised KeyError('backend'), causing every completed invocation to be labeled INVALID. Example from R1-T04-S300000: exit 0, avg_ts=7.804768, backends=CPU, devices=none; note "'backend'". The underlying benchmark produced valid data. Original run: 20261220T215158591697Z.

The original self-tests passed because their fixture used the expected singular property; actual-version schema validation was missing. This is a test coverage defect in AlbertIQ automation.

## Correction and evidence preservation

The operator generated run_ab_v2.py by changing the single lookup to prefer backends, falling back to backend, while retaining CPU, build, thread, polling, workload, positive finite rate and effective OpenMP spin checks. The original script's SHA-256 was checked against its recorded manifest. Reprocessing read original JSONL/stderr and retained timeouts; no inference was repeated. Output directory suffix -reprocessed-v2. Original and reprocessed SHA256SUMS checks both reported PASS by the operator. Raw artifacts were not supplied to the document assembler.

The original script is deliberately retained, because it identifies the historical run. Use run_ab_v2.py for future approved diagnostic runs. Do not overwrite the original evidence directories.

## Regression verification

- Existing eight synthetic automation tests rerun against corrected runner.
- New b13368 regression fixture with actual relevant fields: plural backends, CPU, build 13368, rate 7.804768. Expected positive result; negative CUDA case rejected.
- 9/9 tests passed in the document assembly environment; no actual node benchmark executed there.
- MAXIOMEN results: 15/15 complete samples revalidated offline; 3/3 original timeouts retained.

## Prevention

Before a multi-minute matrix, run a bounded real-runtime schema smoke test and validate actual output fields against the pinned build, rather than only mock fixtures. Stop on the first systematic parser INVALID until resolved. Preserve raw outputs and record corrections as separate derived evidence. Future code change to implement an early automatic schema preflight requires review; not implemented in this correction.
