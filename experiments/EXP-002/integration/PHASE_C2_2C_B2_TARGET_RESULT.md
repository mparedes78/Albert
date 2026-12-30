# EXP-002 — C2.2C-B2 target diagnostic result

**Disposition:** INTEGRATED-CAPTURE-PROBE-PASS; diagnostic only.
**Evidence:** c2-integrated-20261222T063358336473Z; owner-reported integrity PASS.
**Regression:** 37 contract + 48 adapters + 130 integration = 215/215 target.

| Verified CLI version | Value |
|---|---|
| Guest lscpu | 2.39.3 |
| Guest NVIDIA-SMI | 620.73.04 |
| Host NVIDIA-SMI | 621.40 |

All nine native host invocations completed with verified-empty jobs. Private
source replay: PASS; 14 references, 42 observations, 39 known, 3 unknown.
No required missing observations or schema issues. GPU capacity and identity
consistent (8151 MiB). Exact executable hashes and Windows CIM internal
provider provenance remain pending.

| Measurement | Observed |
|---|---:|
| Elapsed | 6929.924 ms |
| Windows peak sampled tree RSS | 116875264 bytes |
| Guest peak sampled tree RSS | 90288128 bytes |
| Host minimum available RAM | 16099368960 bytes |
| Guest minimum available RAM | 15754665984 bytes |
| Host minimum free disk | 60954042368 bytes |
| Guest/evidence minimum free disk | 1020513423360 bytes |
| GPU minimum free dedicated memory | 6133673984 bytes |
| Windows / guest / GPU max gap | 255.879 / 137.239 / 318.870 ms |

All observed resource limits were respected. Report reviewed; private source
evidence remains on MAXIOMEN and was not independently copied or verified in
this development environment. Sampled measurements are not continuous proof.
Formal gates: NOT RUN.
