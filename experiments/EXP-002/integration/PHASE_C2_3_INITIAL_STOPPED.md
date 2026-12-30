# EXP-002 — C2.3 first formal attempt (STOPPED)

Run: formal-20261222T105952448642Z. Owner-reported sealed evidence integrity
PASS. First attempt stopped after 6.609 s, no subsequent attempts/retries.
T05 PASS (243/243 fixed regression suite); T01–T04, T06–T07 NOT RUN.

Round 01 report: host PASS; all nine native invocations verified-empty;
guest/host RSS and reserves within limits; 39 known and 3 unknown observations;
schema issues zero, private source replay PASS, consistent GPU identity.
Stop reason: gpu-guard-window-not-enclosing. Final recorded WSL NVML UTC sample
11:00:05.029593Z; snapshot collection end 11:00:05.125815Z; deficit 96.222 ms.
No evidence of a resource breach. Cross-context UTC skew is a plausible
explanation, not an independently measured cause. The wrapper's cleanup
UNVERIFIED incorrectly discarded the positive per-provider cleanup evidence
when a later guard stopped the round. Do not alter the sealed original trial.

## Amendment R1

Take real additional closing NVML samples when needed, every <=50 ms wait
while original guards remain active, at most one second total closing loop.
Require actual UTC window enclosure; no timestamp adjustment, tolerance,
reserve or sample-gap relaxation. If the first sample cannot enclose the
beginning or the tail still fails, STOPPED. Capture deadline remains 60 s.
Record verified native cleanup only when all nine expected reports prove
natural empty completion, regardless of later snapshot status. Unknown
cleanup stays UNVERIFIED.

Five new offline regressions: 96 ms tail, frozen clock, late first sample,
verified cleanup on later stop, partial report unverified.
248/248 development tests (37 contract, 48 adapter, 163 integration).
Target regression and separate owner approval for a new formal run pending.
A rerun must have a new run ID; old trial remains part of research evidence.
Unresolved provenance, forced cancellation, physical identity, public
privacy and other documented limitations remain. No claim of formal PASS.
