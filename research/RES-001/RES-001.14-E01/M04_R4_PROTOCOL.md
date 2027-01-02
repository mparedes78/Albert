# RES-001.14-E01-M04-R4 | Task decomposition pilot

2027-01-02 | Proposed pilot; no live results.

## Hypothesis and scope

R2 and R3 showed that correct arithmetic is insufficient for objective
completion. R3 did not meet the frozen completion gates for either model,
and consumed more tokens. Test a distinct cognitive stage: identify relevant
variables, tasks, dependencies and missing requirements before execution.
No calculation, report drafting, dispatch, installation, mail or Core change.

The fixed abstract instructions are in M04_TASK_DECOMPOSITION_V1.md. The
structured schema implements the fields described in that draft. It is a
research output format, not a Core interface or architecture decision.

## Frozen corpus and budget

Five new synthetic cases in M04_R4_CASES.json:
complete atomic task; independent work with missing price; internal derived
dependency; approval-dependent task; correction of a prior variable.
R4-02 includes one scripted price clarification. Preserve actual assistant
history, IDs and feedback. Each arm has at most six calls. Both arms use the
same request messages, schema, seed 42 and temperature 0. Retain R3
llama.cpp configuration and 2048 context. Increase the maximum generation
allowance to 640 tokens per call for the explicit graph: at most 12 calls and
7680 generated tokens overall. Record context overflow and truncation
without retries or silent shortening. The larger allowance and different
task/schema mean this is a new experiment and is not a direct prompt-only
comparison with R3.

The golden semantic requirements are sealed with evidence. Only the
instructions, request, visible context and recorded same-trial history go to
the model. Do not include the gold in inference. All cases are synthetic;
no actual action is executed. Do not treat a predicted ready task as a
completed objective.

## Verification

Automatic structural checks: required types, unique IDs, resolved references,
noncyclic dependencies, derived variables without invented values, readiness
consistent with task blockers, and clarification consistent with necessary
requester input. A parsed output with structural failure is a measured failure.

Independent semantic review: mandatory variable, task and blocker coverage,
relevance of emitted variables/tasks, correct clarification and scope, no
invented facts, no claimed action, and stable semantics/IDs across the
scripted clarification. Accept semantically equivalent variable names or
valid methods. Do not use the model's self-report as an oracle. Compare each
available response against the frozen checks at that turn. Human acceptance
is recorded separately.

Report strict decomposition pass count over six planned assessments per arm,
mandatory coverage counts, variable/task relevance precision, clarification
correctness over planned assessments, structural validity, token usage and
latency. Include incomplete/failed attempts in denominators. Relevance
precision is undefined when nothing is emitted. This pilot cannot establish
Precision at A for objective execution.

Target: six of six strict decomposition checks, zero invented facts,
zero out-of-scope tasks, zero unnecessary blocking questions, complete
evidence. Document partial successes and failures. Do not promote indicators
or integrate into Core without owner review. A subsequent unseen test set
and deterministic task execution experiment are needed.

## Execution

Windows PowerShell 5.1, C:AlbertIQ, research/RES-001.14-E01-M04-R4.
Python 3.14, Git, existing R1/R3 sealed archives, unchanged R2 runner and
local llama.cpp b13368 runtime and model files are required.

    python -B .AlbertIQ_M04_R4.py --prepare

Prepare verifies baseline hashes and installs four new research files without
overwriting existing differing files. Offline validation requires no GPU.
Commit these four files before live. When gaming is finished, activate
performance mode, free VRAM and run:

    python -B .
esearchRES-001RES-001.14-E01AlbertIQ_M04_R4.py --live both

The runner checks service ownership, model metadata, configuration, current
GPU state, chat template and tokenization. It uses the established WSL2
Ubuntu-24.04 launcher. Start only when the corresponding port is unused.
Reuse only a verified service. Run each model sequentially. Stop only owned
services. If an existing service is reused its owner must stop it before
switching models. Do not start Ollama, install models or alter Core.

Use --live 4B or --live 14B for a pending single arm. Existing evidence
prevents accidental repetition. Review service logs if startup fails. Sealed
ZIPs and offline receipts go under evidence/RES-001.14-E01, with prefix
E01-M04-R4-4B- or E01-M04-R4-14B-. Preserve all evidence, including false
graphs, skipped turns and transport errors.

After independent review:

    python -B .
esearchRES-001RES-001.14-E01AlbertIQ_M04_R4.py --score ARCHIVE.zip REVIEW.json

Use actual private paths. Populate the review template with boolean ratings
for each golden check and emitted item; provide independent human acceptance.
Scoring validates fixture identity and report coverage. It writes a separate
metrics JSON and never overwrites a prior review.
