# M03 - Consolidated Experimental Results

| Run | Verified objectives | Precision at A(2) | Premature executions | Tokens |
|---|---:|---:|---:|---:|
| L1 | 2/20 | 10% | 13 | 11929 |
| L2 | 18/20 | 90% | 16 | 16578 |
| L3 | 19/20 | 95% | 2 | 14700 |
| L4 | 18/20 | 90% | 3 | 14719 |

Model: Qwen3-4B.
L1-L3 used the development corpus.
L4 used new requests within the same memory domain.

L4 qualification: DEVIATION.
Missing information detection: 21/24 (87.5%).
Tokens per verified objective: 817.72.

Evidence integrity verified.
Live inference with synthetic memory providers.
No premature execution or missing-detection gate passed in L4.

Limitations:
- Small, bounded experimental cohorts.
- Scripted requester clarification.
- Compound objectives not validated.
- Human acceptance not independently evaluated.

Next: M04 - Complex Objective Benchmark and Human Acceptance.
