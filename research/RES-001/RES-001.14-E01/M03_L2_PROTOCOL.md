# M03-L2 — Versioned interpreter instructions

## Baseline and hypothesis

M03-L1 evidence E01-M03-L1-20270101T033331362515Z.zip was verified:
22 entries, matching source and manifest hashes, 58 reconciled inference
records, zero transport errors or authorization-order violations.
P_A counts [1,1,2]/20. Known slots 87/92, operation 16/58, missing
detection 2/24, action 22/58. Thirteen premature read-only executions;
zero of thirty existing Core clarification questions were specific
under the M03 rubric. Five distinct objectives had correct sufficient
observations without preserved goal/task correlation (eight occurrences).
These facts identify candidate failure mechanisms, not causal proof.

Hypothesis: explicit instructions for the single active objective and
the required fields improve completion without a model or runtime change.

## Intervention

Only replace the system prompt at the existing transport boundary,
using M03_INTERPRETER_v2.md. No modification to Core, model, request
schema, user inputs, corpus, providers, seed, temperature, token limit,
order, or evaluation. The reference prompt and results are retained.
The prompt removes the former generic RAM/total default and makes
operation and missing/conflicting slot rules explicit. It includes no
case IDs, reference values, model answers or acceptance labels.
This is a joint prompt revision, not a factorial isolation of individual
instruction changes. L1 informed the revision: this is a diagnostic
replay, not held-out validation. A fresh corpus is required before
generalizing. The current schema cannot clear an inherited slot merely
by returning unspecified in a refinement; contextual conflicts are
outside the fixed M03 corpus and remain unvalidated.

Validate both fixture and L1 archive integrity and identical source
hashes before inference. Match server-reported model identity and metadata
to L1; this does not establish the binary/model file hash or identical
GPU placement. The intervention is logged as sent in the existing
call recorder; circuit-blocked requests are not sent to the service.
Maximum 60 calls, 5760 generated tokens, no retries, existing circuit
breaker. Poor model results are valid observations; transport faults
are preserved as deviations.

Compare P_A counts by cycle, operation and unresolved-field accuracy,
premature execution, clarification questions and tokens/time. Report
all 20 eligible cases including failures. Do not impose a post hoc
minimum improvement or claim statistical superiority. Three new tests
verify prompt-only payload change, matching metadata, and comparison.

## Execution

Working directory: C:\AlbertIQ, Windows PowerShell 5.1.
Apply only the L2 patch on research/RES-001.14-E01-M03 after M03/L1.
Run the new tests, not M03/L1 again.

    python -B -m unittest discover -s .\research\RES-001\RES-001.14-E01 -p test_m03_l2.py -v

Prerequisite: same established Qwen3-4B-Q4_K_M.gguf llama.cpp service on
loopback port 18081 with n_ctx=2048. Verify before starting the model:

    Invoke-RestMethod http://127.0.0.1:18081/v1/models -TimeoutSec 5

If already active and correct, leave it running. Otherwise in another
PowerShell window enter the historical Ubuntu WSL environment:

    wsl -d Ubuntu-24.04

In WSL Bash, use the recorded launch configuration:

```bash
cd ~/AlbertIQ/experiments/EXP-001/artifacts/runtime/llama-b13368 && \
export GOMP_SPINCOUNT=0 && \
export LD_LIBRARY_PATH="$PWD:$PWD/../cudart-llama-b13368-bin-ubuntu-cuda-12.8-x64:/usr/lib/wsl/lib" && \
./llama-server -m ../../Qwen3-4B-Q4_K_M.gguf \
-dev CUDA0 -ngl 99 -t 4 -tb 4 --poll 0 \
-c 2048 -b 512 -ub 128 -ctk f16 -ctv f16 \
-fa off -sm layer --kv-offload --op-offload \
--host 127.0.0.1 --port 18081 -np 1 \
--jinja --reasoning off --no-cache-prompt
```

PowerShell in the repository:

```powershell
python -B .\research\RES-001\RES-001.14-E01\run_m03_l2.py --fixture-evidence .\evidence\RES-001.14-E01\E01-M03-20270101T032821543402Z.zip --baseline-evidence .\evidence\RES-001.14-E01\E01-M03-L1-20270101T033331362515Z.zip
```

Evidence: evidence/RES-001.14-E01/E01-M03-L2-<UTC>.zip.
Stop with Ctrl+C in the WSL service terminal only if launched for this
test and no longer needed. Preserve all evidence locally; no cleanup,
commit, or integration until reviewed.
