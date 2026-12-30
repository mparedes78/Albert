# PROB-005 — Missing service placement evidence

**Status:** corrected instrumentation; subsequent service placement validators passed. 2026-12-21, service-01 CPU. Eight requests valid, load ready 2.77 s; default logs contained HTTP/slot timing but no expected layer/buffer placement records. Automated REVIEW_PLACEMENT blocked continuation. This is insufficient evidence, not demonstrated incorrect placement or llama.cpp defect.

Investigation: local pinned llama-server --help confirmed --verbose and --log-colors. [WA-005](../workarounds/WA-005_Service_Placement_Logging.md) adds detailed logging. v2 tested configuration for three modes and eight unit tests; service-02 then separately stopped on PROB-004. Service-03 v3 collected nine blocks with placement string checks, 63/63 valid requests. Preserve service-01 diagnostic responses (do not count in accepted protocol repetitions). Raw detailed placement and cache telemetry review still required for formal gate.
