# RES-001.14-E01-M04 | Decision pilot, draft 1

## Question

Can the small local model select a useful next action and explain its limits
on the 12 owner-reviewed scenarios? Check the response against the original
human judgment. No action is executed. A single turn cannot establish
objective completion, Precision at A across cycles or human acceptance.

## Materials and review

M04_CASES.json contains [id, Spanish request, simulated context].
The current requests for 009 and 012 follow earlier turns summarized in context.
All observations are synthetic. The examples for 005 and 008 use invented
values to support concrete replies. M04_GOLDEN.json contains [provisional
label, verbatim human feedback, proposed English rubric] by ID. Keep it local.
Review sensitive text before sharing evidence or committing the dataset.
Only the request, visible context, common prompt and output schema go to
the model. The earlier memory-only schema cannot express these decisions.

Labels are analyst interpretations. A label match flags agreement for
review only. Read every answer, including matching labels. Check scope,
useful independent work, targeted clarification, limitations, approval and
correct arithmetic where applicable. Accept equivalent valid paths and
document disagreements. For 002 and 003 the owner's preferred defaults
are hidden, so a clarification can be defensible. For 008 a useful report
can qualify as answer or partial. Do not infer an actual policy violation
from an unexecuted proposal. Keep missing and invalid outputs visible.

## Execution and evidence

First arm only. Use Python 3.14, Windows PowerShell 5.1, C:\AlbertIQ,
branch research/RES-001.14-E01-M04. The local llama.cpp server uses the
[M03-L3 startup configuration](M03_L3_PROTOCOL.md#execution). Reuse a
verified running service. The runner checks one Qwen3-4B-Q4_K_M.gguf,
2048 context on loopback 18081. Temperature 0, seed 42, no retries,
12 independent calls at most, maximum 3840 generated tokens in total.
Stop after three consecutive transport errors and archive skipped cases.
Provider usage may be unavailable. No live score threshold is assumed.

    python -B -m unittest discover -s .\research\RES-001\RES-001.14-E01 -p test_m04.py -v
    Invoke-RestMethod http://127.0.0.1:18081/v1/models -TimeoutSec 5
    python -B .\research\RES-001\RES-001.14-E01\run_m04.py --live

Require clean offline checks first. Verify the archive in
evidence/RES-001.14-E01/E01-M04-4B-<UTC>.zip. Keep failures for diagnosis.
Stop only a service started for the pilot with Ctrl+C. Preserve evidence.
No Core or remote changes. Before a later 14B arm, verify backend,
configuration and hardware feasibility and freeze identical visible input,
order and rubric. Report provider differences. No comparison is claimed yet.
