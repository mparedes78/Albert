# M03-L3 — Missing-slot instructions and token economy

## Evidence and hypothesis

L2 achieved 4/14/18 verified objectives out of 20 after cycles 0/1/2.
All 42 inference records, manifest and source hashes reconciled; no
transport or authorization-order failures. However missing-field
detection was only 4/24, and premature read-only execution occurred
16 times. L2 used 15739 input + 839 output = 16578 tokens, 921 tokens
per independently verified objective. L1 used 11929 total tokens for
two objectives (5964.5 per objective). Lower resource cost per accepted
objective does not mean lower total input cost.

Hypothesis: compact instructions with explicit missing-slot examples
improve recognition of insufficient requests while maintaining task
correlation and reducing resource cost per verified objective.

## Design

Change only the versioned prompt from M03_INTERPRETER_v2.md to
M03_INTERPRETER_v3.md. Use the same Qwen3-4B model, 20 M03 objectives,
order seed 42, schema, context, providers, execution/verification and
two-exchange limit. No model, policy or Core changes. Examples teach
the missing-slot semantics; they do not include hidden case labels.
This is diagnostic tuning on a previously seen corpus, not held-out
generalization. Reserve new requests for the subsequent qualification
gate and do not introduce a second model yet.

Preflight verifies the original synthetic fixture, L2 archive, prompt,
source hashes and model metadata. Same P1 adapter and transport limit:
60 requests, 5760 maximum completion tokens, no retries. Preserve
failed records and circuit-open deviations.

Measure P_A at each cycle, operation, known and missing-slot correctness,
premature executions, question specificity, input/output/total tokens,
tokens per independently verified objective, total elapsed time and
elapsed time per verified objective. A zero successful denominator or
unreported counts yields null. Compare L3 with existing L2 evidence;
do not repeat L2. Report any tradeoff between accuracy and cost.
Target direction: retain or improve L2 completion, reduce unsupported
assumptions, eliminate premature execution and reduce tokens per
verified objective. These are diagnostic objectives, not claimed
achievements. Validate on a new corpus before actual integration.

Four new offline tests validate total-token accounting, null semantics,
zero denominator and compact versioned prompt.

## Execution

Windows PowerShell 5.1; C:\AlbertIQ, existing research/RES-001.14-E01-M03
branch. Apply the L3 patch and run only:

```powershell
python -B -m unittest discover -s .\research\RES-001\RES-001.14-E01 -p test_m03_l3.py -v
Invoke-RestMethod http://127.0.0.1:18081/v1/models -TimeoutSec 5
```

The model must be the same as L2. If it is already running, do not restart.
If unavailable, open a separate PowerShell terminal:

    wsl -d Ubuntu-24.04

WSL Bash (historical launch configuration):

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

PowerShell at C:\AlbertIQ:

```powershell
python -B .\research\RES-001\RES-001.14-E01\run_m03_l3.py --fixture-evidence .\evidence\RES-001.14-E01\E01-M03-20270101T032821543402Z.zip --baseline-evidence .\evidence\RES-001.14-E01\E01-M03-L2-20270101T034313582331Z.zip
```

Evidence: evidence/RES-001.14-E01/E01-M03-L3-<UTC>.zip.
Stop the service with Ctrl+C only if started for this run and no longer
needed. Preserve evidence, no cleanup or automatic commit.
