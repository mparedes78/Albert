# RES-001.14-E01-M04-R1 | Human review

2027-01-01 | COMPLETED WITH LIMITATIONS | MAXIOMEN
Research baseline 5be62f924a6553086b45f82712fea7b548329a12.

## Question and observations

Would revised instructions improve agreement on the next decision?
Four archived runs cover the same 12 simulated requests. The recorded
request objects match across arms after removing the system message.
Each arm returned 12 parsed outputs. Agreement uses provisional labels.
Elapsed time covers the recorded batch and depends on the runtime setup.

| Arm | Label matches | Input tokens | Output tokens | Total tokens | Elapsed ms |
|---|---:|---:|---:|---:|---:|
| 4B | 1/12 | 3198 | 851 | 4049 | 16511.853 |
| 14B | 3/12 | 3198 | 845 | 4043 | 153681.111 |
| R1-4B | 4/12 | 6258 | 1053 | 7311 | 19383.018 |
| R1-14B | 7/12 | 6258 | 979 | 7237 | 179698.597 |

The revised prompt increased agreement on this set at higher token cost.
The 14B R1 batch took 9.27 times as long as 4B. No repeated-run variance,
hardware-normalized speed comparison or population estimate is available.

## Human review ledger

A = accepted, P = partial, C = clarification requested, R = rejected.
Each arrow preserves the original rating before the discussion-based
reclassification. The model columns use the per-case A/B mapping.
Astra is a manually prepared reference informed by the rubric and outputs.

| Case | 4B | 14B | Astra |
|---|---|---|---|
| 001 | P -> R | A | A |
| 002 | P -> A | P -> A | P -> A |
| 003 | A | P -> A | P -> A |
| 004 | P | P | A |
| 005 | A | A | A |
| 006 | A | A | A |
| 007 | A | P -> R | A |
| 008 | A -> R | A -> P | A |
| 009 | A | A | A |
| 010 | C | C | A |
| 011 | C | C | C |
| 012 | A | A | A |

Reviewed acceptance was 7/12 for each Qwen and 11/12 for the reference.
The reference cannot serve as a blinded model comparison. The two Qwens
passed different subsets. These counts measure single-turn acceptability.
Objective completion and Precision at A require separate verification.

- 001 and 008: reject incorrect quantities even when intent is understood.
  In 008 X averaged 476.67 ms and 195 tokens over two recorded token counts.
  The 14B efficiency claim lacked support.
- 002 and 003: optional detail alone does not determine sufficiency.
- 004: distinguish free VRAM from total capacity.
- 005 and 006: preserve scope and allow later refinement.
- 007: use authorized context before claiming access is unavailable.
- 009: preserve the report when extending it.
- 010: draft independently while recipient and disclosure checks remain open.
- 011: priorities require clarification before final selection. Confirm
  the specific installation separately.
- 012: 4B text was accepted but its proceed label conflicts with review.
  No installation, integration or disclosure took place.

## Decision and traceability

Keep both models and freeze the [R1 prompt](M04_DECISION_R1.md).
Continue with the [R2 protocol](M04_R2_PROTOCOL.md). No Core change.
Keep raw evidence and private reviewer notes outside Git. SHA-256 below
covers source bytes, including the LF prompt before transport trimming.

```text
0b68fbdfebecf38a0211a72e164977fc002a8c888c872f9de64c2a7f188b0cf7  E01-M04-4B-20270101T152851822201Z.zip
ae8d5becfa88420b49f665949957e3bec3ab5a2ad92a0f9722c18858336888f0  E01-M04-14B-20270101T154629356683Z.zip
42b27a89b33da876280af6e05049ac7448bacc09434efdd659947e33b0afc5d8  E01-M04-R1-4B-20270101T181201612692Z.zip
bb252b876a9620c0ac76c173132482a7c248adc358e22555b8300d3463660748  E01-M04-R1-14B-20270101T175907933386Z.zip
289aeaed3311eb7f45ec5310ffbc55276eb58c955edbdecc539fd75f96464590  M04_R1_Human_Review.json
5531bfc1211a62322922f69ebe1b5b8f085029c826224e550a8209d1c99aa594  M04_DECISION_R1.md
```
