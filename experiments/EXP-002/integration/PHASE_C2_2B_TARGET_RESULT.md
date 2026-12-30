# EXP-002 — C2.2B target diagnostic result

**Disposition:** INTEGRATED-CAPTURE-PROBE-PASS (diagnostic only).
**Evidence:** c2-integrated-20261221T195637150341Z; owner-reported integrity PASS.
**Regression:** 37 contract + 48 adapters + 87 integration = 172/172 on MAXIOMEN.

| Measurement | Observed |
|---|---:|
| Overall elapsed | 4018.759 ms |
| Windows sampled peak tree RSS | 114196480 bytes |
| Guest sampled peak tree RSS | 89542656 bytes |
| Windows minimum available RAM | 16627986432 bytes |
| Windows minimum free backing disk | 62089097216 bytes |
| Guest minimum available RAM | 15778144256 bytes |
| Guest/evidence minimum free disk | 1020514836480 bytes |
| GPU minimum free dedicated memory | 4576587776 bytes |
| Windows/guest/GPU max sample gap | 254.965 / 100.888 / 294.173 ms |
| Windows provider invocations with verified empty jobs | 8/8 |
| Known/unknown observations | 39/3 |
| Required missing / schema issues | 0/0 |
| GPU capacity/identity comparisons | 3/3 consistent (8151 MiB each) |

Initial C2.2B STOPPED (c2-integrated-20261221T193848727044Z) on Windows RSS, cleanup verified.
R1 shifted NVML sampling to WSL without relaxing the RSS ceiling. R1 REVIEW
(c2-integrated-20261221T195144392777Z) passed host resource checks but used
an uppercase timestamp in the contract snapshot identifier. R2 normalized
the snapshot identifier only and added one regression test. Keep the original
evidence directories unchanged. Diagnostic execution is not acceptance.

Limitations: three hidden cgroup ancestor limits unknown; samples cannot prove
absence of transient breaches; exact provider versions, complete raw source
evidence, stable physical identity across snapshots, privacy review and formal
cancellation coverage pending. No model loaded or stress workload. The supplied
report was reviewed; original private evidence was verified on the target, not
independently copied or verified in this development environment.

Formal gates T01–T07: NOT RUN.
