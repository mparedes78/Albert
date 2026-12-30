# BUG-G2-001 — Intermittent first capture failure

## Evidence and hypothesis

Owner report: three failed attempts with native-endpoint-failed, capture
888/1078/783 ms and zero audio; intervening successful captures 3430/5798
ms with 2700/5240 ms audio. Warm Parakeet decoding 237/190 ms; model load
2446 ms. The generic exit did not classify Windows driver errors,
overflow, short frames or timing. Exact cause remains unknown. The
parent displayed Listening before opening the device. Hypotheses:
cold PortAudio startup, small reads or initial buffer instability.

## Corrective experiment

Native worker requests high device latency and reads 100 ms blocks
(split into 20 ms detector frames). Before reporting READY it requires
two consecutive valid blocks, discarding explicitly counted invalid
startup blocks only, bounded to twenty blocks. No speech is requested
during this warmup. It reports READY over the existing private pipe
before accepting the endpoint capture. Parent displays Preparing first,
then Listening only once READY is received. Any post-ready overflow,
short frame, deadline or known stream failure stops rather than retries.
Known failure codes are allowlisted; device details are not exposed.
Pipe deadlines and child cleanup remain bounded; WSL interop process
termination is not proof of Windows child cleanup. No background
recording or retention; resident ASR, permissions and fallback intact.
Initial warmup buffer validation is not a guarantee that the driver
will not subsequently fail. Higher requested latency may add delay.

## Acceptance

Repeat at least six consecutive explicit captures on the same mic,
including previously alternating failures, then repeat after an idle
period. Report first attempt result, startup discarded blocks, failure
reason if any, endpoint and warm ASR timings. Include silence and
confirmation-cancel. Require no unexplained alternating failures and
no action on invalid audio. If capture still fails, retain the precise
error and review native backend, rather than adding a hidden retry.
Actual Windows device validation pending. 188 offline tests passed,
six new simulated readiness and failure tests. EXP-002 unchanged.
