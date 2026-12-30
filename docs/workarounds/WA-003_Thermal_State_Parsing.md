# WA-003 — Exact thermal-state parsing

Related: [PROB-003](../problems/PROB-003_Thermal_Telemetry_False_Positive.md). Corrective instrumentation change, not a driver patch.

Accept exactly two comma-separated values Active or Not Active, case-insensitive with surrounding whitespace trimmed. Active if either is active; reject missing/malformed/unknown fields. Preserve sustained >=10 s slowdown stop, temperature observation, normal profile and manual warning/instability stop. v3/v4 also screen idle samples. Test all four state combinations, case normalization and invalid inputs. Nine operator v2 cases passed; later host runs collected. Rollback requires a reviewed replacement; do not return to known false-positive substring parser or disable safety controls.
