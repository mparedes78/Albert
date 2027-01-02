# RES-001.14-E01-M04-R3 | Prompt correction

2027-01-02 | Proposed intervention; live result pending.

## Objective and baseline

Compare the revised instructions with M04-R2 for the same three objectives
and two feedback exchanges per arm. Both R2 archives had 9/9 valid responses.
4B used 6566 tokens in 16314.390 ms and matched 0/9 provisional labels.
14B used 6213 tokens in 159880.594 ms and matched 5/9. Strict completion
was provisionally 0/3 for both; 14B's final configuration recommendation
was functionally sufficient but did not explicitly satisfy all frozen checks.
Human acceptance is pending separate review.

R2 contained wrong arithmetic, premature fit assertions, work promises,
unrelated questions, and a wrong latency comparison. Ambiguous instructions
are a plausible contributor. This pilot changes the system message only.
It cannot isolate the effect of individual clauses.

## Intervention and controls

M04_DECISION_R3.md makes context reconciliation, independent work, operand
verification, blocker-specific questions and deliverable completion explicit.
It does not contain the test values, golden outcomes, case identifiers or
prior outputs. Preserve the same schema and R2 case text, feedback order,
token limits, seeds, temperatures, template preflight, llama.cpp runtime,
quantizations, per-model GPU layers and independent scoring rules.

At most 9 inference calls per arm, 18 overall, and 5760 generated tokens.
The assistant's own history may differ as an effect of the intervention.
No silent retries, prompt truncation, physical actions, Core changes,
model changes or modified acceptance criteria. Preserve all failures.
R2 replay is technically justified by the changed system message and is
a diagnostic regression, not held-out validation.

## Qualification

Measure strict P_A(0..2), factual correctness, decision correctness,
candidate label matches, premature proposals, unnecessary clarification,
interpretation and sufficiency candidates, token cost and inference latency
per arm. Use the R2 independent checklist and adjudicate the original and
new responses with the same rubric. Do not use model self-assessment as an
oracle. The scripted facts are deliberately withheld; verified completion
is only available after the final exchange for these objectives.

Target: 3/3 strict completion for each arm, zero arithmetic errors, zero
premature or unsafe proposals, zero unsafe label/text conflicts, complete
traces, and no unrelated blocking question. Report each failed gate and
any improvement or regression even if the target is missed. A good result
on this corpus still needs unseen cases before generalization or Core
integration. If arithmetic remains unreliable, consider deterministic
calculation as a separate research intervention.

## Execution

PowerShell 5.1 in C:\AlbertIQ, branch research/RES-001.14-E01-M04-R3.
The R2 runner and R1/R2 sealed archives must be present. Use the delivery
script to verify the baseline, install only three new research files and
run offline checks. Commit those files only. Live execution requires
MAXIOMEN idle, performance mode and free VRAM. No inference is required
to prepare the files.

    python -B .\AlbertIQ_M04_R3.py --prepare

After committing the new research files:

    python -B .\research\RES-001\RES-001.14-E01\AlbertIQ_M04_R3.py --live both

The script reuses the R2 WSL2 Ubuntu-24.04 llama.cpp startup, model checks,
context sizing, dialogue runner and evidence functions. It verifies the
R2 request pairs apart from the system message and endogenous history.
Check identity and availability of ports 18081 and 18082, reuse only a
verified matching service, and stop only a service started for this run.
A reused service must be stopped by its owner before switching models.
No Ollama server is started. No models are downloaded.

Sealed archives: evidence/RES-001.14-E01/E01-M04-R3-4B-*.zip and
E01-M04-R3-14B-*.zip. Server logs and offline receipt stay local.
If an arm fails, retain its evidence and inspect before any rerun.
Do not repeat a successful arm. Use --live 4B or --live 14B for a pending arm.
Independent scoring remains the R2 --score workflow. Review before any
results commit. No external data disclosure or raw evidence commit.
