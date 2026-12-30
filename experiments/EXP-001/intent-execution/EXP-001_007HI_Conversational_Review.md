# EXP-001 / 007-H and 007-I — Accuracy and clarification review

**Disposition:** review complete. Text goals met in this sample. Voice goal partially met. General clarification ability remains unverified.

## Question and method

Can a requester and Albert reach a shared goal without forcing a specific first interpretation? Evaluate complete exchanges against the recorded snapshot and requester goal. Distinguish accuracy of each stated fact from coverage of the request. Review every turn, including turns after the first sufficient answer. No new inference runs or changes to original results.

| Evidence | Setup | Recorded cost |
|---|---|---|
| INTENT-E2E-007-H-20261230T183825429773Z.zip | Local Qwen3-4B Q4_K_M, one snapshot, scripted requester | 22 replies, 18.14 s, median 566 ms per reply |
| INTENT-E2E-007-I-20261230T201145007712Z.zip | Whisper Base CPU, Realtek headset, same model, fresh readings, keyboard consent | Six accepted voice inputs, 11 recordings, 188.78 s including human time |

Both SHA-256 manifests checked. Neither run profiles hardware utilization. The voice archive has no audio. The scripts and original logs in both ZIPs remain authoritative.

## Findings

- **007-H.** All 12 text objectives were satisfied by the second answer at the latest. Six of ten ordinary tasks were complete on the first reply (H05–H10). H01–H04 shared an opening and resolved after one requester reformulation. H11 and H12 accepted both planned corrections. These are correlated scripted cases, not an accuracy estimate for general conversations.
- All 22 text replies used figures consistent with the snapshot. The automatic checker reported 10/12 candidates. It discarded useful lists ending in optional questions. H01, H08 and H10 incurred four redundant turns in total. The first sufficient reply was respectively turn 2, 1 and 1. The second H08 reply omitted disk capacity already given earlier.
- No H reply withheld the requested information to require clarification. Echoes and optional closing offers explain the question flags. The test did not establish whether Albert asks a useful question when a necessary detail is truly missing.
- **007-I.** I1 gave the RAM total, 31.40 GiB, without naming RAM. I2 correctly stated 7.96 GiB total VRAM. The requested available VRAM was 2.88 GiB in that same snapshot. The value was not reported. This is partial coverage, not a fabricated number. No third query tested recovery. The input already specified available video memory, so a further question was unnecessary.
- Opening and closing the same test window (PID 35188) followed separate typed approvals. The I4 transcription was blocked before the explicit refusal path, so refusal was not tested there. Chrome was denied. Spoken output was unavailable. Keep the original I status DEVIATION.

## Evaluation decision

1. Judge each objective at conversation close. Record first sufficient turn separately. Keep a correct partial answer distinct from a wrong or unsupported assertion.
2. Give a useful answer when the evidence supports one. Let either actor narrow the request. Ask for a specific missing detail only when it materially affects immediate fulfillment and the context cannot resolve it. Never infer permission from clarification.
3. Check resource, metric, unit, value and snapshot together. Log optional offers, repetitions, necessary questions, authorization and transcription retries separately. A question mark cannot invalidate a factual answer.
4. Before broader acceptance, replay I2 with an optional additional turn, compare an underspecified but answerable request with one that genuinely needs a missing detail, and verify explicit refusal without a state change. Keep first-turn, recovered and unresolved outcomes separate.

This closes the review only. It does not approve unrestricted actions, voice authentication or the full EXP-001 integration.
