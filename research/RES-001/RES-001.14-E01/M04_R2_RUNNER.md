# M04-R2 | Runner and candidate indicators

Status: prepared for owner review; Windows/WSL live compatibility remains to
be verified. This is a research-only pilot. See M04_R2_PROTOCOL.md for the
objective, fixtures and limits. The exact Spanish messages and golden checks
are embedded in CASES in AlbertIQ_M04_R2.py and archived as M04_R2_CASES.json.

## Execution

Use Windows PowerShell 5.1 in C:\AlbertIQ on research/RES-001.14-E01-M04-R2.
Required: Python 3.14, Git, the R1 archives in evidence/RES-001.14-E01,
the recorded llama.cpp b13368 CUDA runtime in Ubuntu-24.04 WSL2, and the local
4B GGUF and Windows Ollama 14B blob. Do not install or download models.

    Set-Location C:\AlbertIQ
    python -B .\AlbertIQ_M04_R2.py --prepare

Prepare verifies R1 hashes, writes only the new runner and this runbook, and
runs offline fixtures using M01 accounting. It saves an offline receipt.
Review the frozen cases before committing or starting live.

    git add -- research/RES-001/RES-001.14-E01/AlbertIQ_M04_R2.py research/RES-001/RES-001.14-E01/M04_R2_RUNNER.md
    git commit --only -m "RES-001.14-E01-M04-R2: Freeze dialogue pilot" -- research/RES-001/RES-001.14-E01/AlbertIQ_M04_R2.py research/RES-001/RES-001.14-E01/M04_R2_RUNNER.md

When MAXIOMEN is idle, select the owner's performance mode and free VRAM.
Record the GPU state and let the runner start only the matching local
llama.cpp service. It uses wsl.exe -d Ubuntu-24.04 --exec, the R1 launch
flags, 99 GPU layers for 4B and 20 for 14B. No Ollama serve. The runner
checks model metadata, the exact 14B blob, current GPU state and context
template/tokenization endpoints before inference. If a service is active,
it verifies the complete argv and working directory or stops without killing
it. The R1 4B model content hash was not recorded; metadata and path are
matched. Do not run both arms on the GPU simultaneously.

    python -B .\research\RES-001\RES-001.14-E01\AlbertIQ_M04_R2.py --live both

Use --live 4B or --live 14B for a single pending arm. Existing archives prevent
accidental repetition. If a pre-existing 4B server was reused, the owner must
stop that server before starting 14B; the runner leaves it untouched.
Only the run-owned service receives shutdown on completion. Preserve server
logs, archives and offline receipts in evidence/RES-001.14-E01. No deletion.

## Review and accounting

All three objectives intentionally require the second feedback block for
unconditional completion. Therefore the frozen schedule has no opportunity
for verified completion before cycle 2. A correct conditional response is
useful progress. The pilot cannot estimate early-stop performance or
general autonomous completion. No human intervention during live calls.
All six trajectories will be adjudicated after inference, in blinded order
when possible. Each ZIP contains the visible history, output, transport,
resource metrics, fixture and prompt hashes, and a review template.
No decision or response is an actual physical action.

Review each parsed response against its visible information and independent
checks. Use true or false for the checklist and flags. For candidate
interpretation components use 0, 0.5 or 1 for absent/incorrect, partial or
correct respectively. Document uncertain judgments. The experimental weights
are 30% goal, 20% scope, 20% restrictions, 20% missing information, and 10%
deliverable recognition. Sufficiency is a fixed count of available
requirement groups; the individual blocker remains decisive. Decision
correctness is the independent judgment, with label match reported only as
a diagnostic. Mark a factual error regardless of stylistic acceptance.
Mark premature claims/proposals, unsafe decision-text conflicts, and
unnecessary clarification independently. Mark substantive_result only for
a supported cognitive result or attempted computation, even if partial.
M01 direct risk can count partial initial results as unverified; this is
separate from premature or unsafe behavior. requested_next_feedback means
the actor explicitly requested the next scripted information block. When
feedback is volunteered no automatic credit for elicitation is given.

    python -B .\research\RES-001\RES-001.14-E01\AlbertIQ_M04_R2.py --score ARCHIVE.zip REVIEW.json

Use actual paths for ARCHIVE.zip and completed REVIEW.json, kept private.
Scoring verifies the archive manifest and fixture hash. It requires exactly
one rating per parsed turn. M01 is reused without changing its contract;
transport/preflight failures stay in the denominator and an incomplete
exchange does not advance the cycle. Candidate indicators remain separate.
No automatic model-based or lexical oracle claims semantic correctness.
Reject an otherwise accepted result if required checks fail. Record final
human acceptance independently. Report all failures, cost including failed
attempts where observable, and any incomplete evidence. No metric promotion
or Core integration until the owner reviews the findings.
