# EXP-002 — C2.2A real-provider diagnostic target closure

Status: target diagnostic PASS in stated host-only scope; formal gates NOT RUN.

- MAXIOMEN regression tests: 140/140.
- Refactored synthetic probe: `c2-monitor-20261221T185945789741Z`, MONITOR-PROBE-PASS, verified-empty, evidence integrity PASS.
- Real-provider diagnostic: `c2-provider-20261221T185952321014Z`, PROVIDER-PROBE-PASS, evidence integrity PASS; native Windows Python 3.14.6.
- All 7 invocations exited naturally with status 0, verified-empty cleanup and no stderr; no membership churn retries. Total 6324.825 ms; maximum active sample gap 256.809 ms; maximum sampled Windows working-set sum 114253824 bytes; minimum available RAM 15926083584 bytes; minimum host disk free 62226997248 bytes; minimum dedicated VRAM free 3502243840 bytes (post reading).
- Provider elapsed including setup (ms): NVIDIA initial 110.436; CPU 1669.377; installed memory 645.217; available memory 2737.346; OS 642.696; storage 412.616; NVIDIA final 105.985.
- Resource limits met. Peak RSS ~109 MiB against 128 MiB; small remaining observed margin informs the next monitor integration. VRAM changed between readings; no attribution to this experiment. Whole capture, host-context provider lifecycle, WSL guards and ongoing VRAM sampling were not validated by C2.2A.

Proceed to C2.2B single integrated diagnostic. Preserve all prior evidence separately. No formal acceptance or inference performance claim.
