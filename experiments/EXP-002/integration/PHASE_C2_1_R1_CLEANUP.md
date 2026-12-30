# EXP-002 — C2.1-R1 cleanup diagnostic correction

## Observation on MAXIOMEN

Initial target diagnostic: STOPPED, cleanup-unverified; evidence integrity PASS, run `c2-monitor-20261221T184401963292Z`. Native Windows Python 3.14.6 available. 19 samples; maximum active sample gap 250.602 ms; peak Windows monitor plus owned job tree working set 63016960 bytes; minimum available host RAM 17610502144 bytes; minimum backing-volume free disk 62413602816 bytes; four owned job processes observed; elapsed 4002 ms. Formal gates NOT RUN. Preserve this negative evidence.

## Hypothesis and correction

Previous native cleanup queried for an empty job and then performed a zero-duration wait on the root handle. Root termination signalling may be delayed relative to job enumeration. This is a hypothesis, not a verified cause. R1 uses the existing two-second total cleanup budget for termination, root signalling and empty-job verification. A timeout/error or deadline breach remains a failure. `cleanup_detail` gives a machine-readable root wait, membership timeout or sanitized native error result without raw identifiers or exception text. Kill-on-close remains a fallback, not proof of cleanup. No resource limits or protocol gates relaxed.

## Offline verification

37 contract + 48 adapter + 32 integration tests = 117/117 PASS on Linux development environment. Five added regressions cover delayed root signalling, root timeout, nonempty-job timeout, native error sanitization and report propagation. These mocks do not prove native Windows behavior. Actual R1 diagnostic remains NOT RUN. The previous C2.1 112/112 test log and target evidence remain unchanged.

## Target follow-up

Apply R1 with conflict-checked installer, run all WSL regressions, then repeat the same native diagnostic once, preserving the initial STOPPED run. A verified native diagnosis requires `MONITOR-PROBE-PASS`, `cleanup_status: verified-empty`, `cleanup_detail: root-signaled-and-job-empty`, verified ledger, resource limits and sample cadence within bounds. If STOPPED, retain evidence and review `cleanup_detail`; do not rerun blindly. Do not execute formal collection. Actual Windows provider lifecycle and full guest/VRAM guard integration remain pending.
