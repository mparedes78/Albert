# EXP-002 — C2.1 native synthetic monitor target closure

Status: synthetic target diagnostic PASS, not real-provider validation, not formal EXP-002 acceptance.

- Target run: `c2-monitor-20261221T184951917573Z`; evidence integrity: PASS.
- Prior run `c2-monitor-20261221T184401963292Z`: STOPPED, cleanup unverified; retained.
- Owner-reported R1 WSL regression: 117/117 tests.
- Native Windows Python: 3.14.6, already installed.
- Samples: 19; maximum active gap: 251.23 ms; sampled Windows controller + owned tree RSS: 63119360 bytes.
- Minimum available host RAM: 16397275136 bytes; minimum free host backing disk: 62273458176 bytes.
- Maximum owned job processes: 4; cleanup: verified-empty; detail: root-signaled-and-job-empty; elapsed: 4005 ms.
- All C2.1 synthetic diagnostic limits satisfied. The R1 bounded wait corrected the observed failure; a delayed root signal is consistent with the result but is not independently proven as the original cause.
- No providers, inference, formal snapshots, guest/VRAM continuous guards or shared OS service attribution validated by this diagnostic.

Proceed to C2.2A; retain both prior diagnostic ledgers unchanged. EXP002-T01–T07 NOT RUN.
