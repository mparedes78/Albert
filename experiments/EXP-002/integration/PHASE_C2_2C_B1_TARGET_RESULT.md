# EXP-002 — C2.2C-B1 target diagnostic result

**Disposition:** INTEGRATED-CAPTURE-PROBE-PASS; diagnostic only.
**Evidence:** c2-integrated-20261221T201212366706Z (target integrity PASS).
**Regression:** 37 contract + 48 adapters + 117 integration = 202/202 target.

Private source replay: PASS; 14 provider references, 42 observations, 39 known
and 3 unknown; no missing required observations or schema issues. GPU identity
consistent across native pre/post and guest, all 8151 MiB. Exact provider
versions remain PENDING. All eight Windows invocations completed with verified
empty jobs.

| Measurement | Observed |
|---|---:|
| Elapsed | 5235.836 ms |
| Windows peak sampled tree RSS | 113451008 bytes |
| Guest peak sampled tree RSS | 89886720 bytes |
| Host minimum RAM available | 16414543872 bytes |
| Guest minimum RAM available | 15777533952 bytes |
| Host minimum free disk | 62081576960 bytes |
| Guest/evidence minimum free disk | 1020514762752 bytes |
| GPU minimum free dedicated memory | 4748865536 bytes |
| Windows/guest/GPU max sample gap | 254.890 / 100.721 / 282.411 ms |

All observed resource limits were respected. The owner's report was reviewed;
private evidence remains on MAXIOMEN and was not independently verified here.
Sampling is not continuous proof. Full raw source evidence, exact versions,
public export and formal cancellation/acceptance gates remain pending.
Formal gates: NOT RUN.
