# PROB-003 — Thermal telemetry false positive

**Status:** corrected and regression-tested; subsequent runs collected. **Scope:** AlbertIQ instrumentation, not NVIDIA defect. MAXIOMEN, WSL2, formal-01 round-1 CPU, 2026-12-21.

Expected: interrupt only sustained active NVIDIA thermal slowdown. Observed: SIGTERM (-15) after parser matched Active inside Not Active; all 24 samples were Not Active, Not Active, GPU temperature 54.66–58.09 C. Original evidence retained; no actual GPU thermal slowdown indicated by those flags. CPU thermal state not established.

Investigation: inspect raw boolean-like thermal state strings from telemetry; exact state parsing is required, not substring matching. [WA-003](../workarounds/WA-003_Thermal_State_Parsing.md) introduces a strict two-field parser; unknown/unavailable state fails closed in subsequent v3/v4 monitor preflight.

Tests: nine exact state/invalid-input cases passed on MAXIOMEN in v2; v3/v4 local and node unit suites passed; later synthetic and service collection completed without thermal-stop false positive. Preserve prior source and evidence. No claim that thermal throttling cannot occur.
