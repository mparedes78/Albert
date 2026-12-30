# EXP-001 — diagnostic addendum (PROB-001 / WA-001)

Date: 2026-12-20 | Status: diagnostic evidence recorded; proposed formal protocol amendment pending owner approval.

## Scope and relationship to the protocol

The original saved EXP-001 protocol is retained as [reference](EXP-001_Experimental_Protocol_0.1.0-draft_REFERENCE.md), with its original proposed status and wording. It was absent from the v0.1.3 archive. The active working repository may hold a later approved version; reconcile rather than overwrite. The owner directed the interactive investigation; this document records what ran, not blanket approval of a new formal run manifest.

Configured Qwen3-4B Q4_K_M and llama.cpp b13368 successfully performed synthetic GPU inference. CPU inference had anomalous scaling at 8/16 threads; process-scoped GOMP_SPINCOUNT=0 with poll=0 restored completion. See [problem and research](../../docs/problems/PROB-001_OpenMP_CPU_Stall_WSL2.md), [workaround and verification commands](../../docs/workarounds/WA-001_OpenMP_Spin_Count_WSL2.md), [CUDA discovery](../../docs/workarounds/WA-002_CUDA_Library_Discovery_WSL2.md), and [operator evidence extract](../../evidence/EXP-001/PROB-001/terminal_evidence_extract.md).

## Test status overlay (not formal acceptance)

| Test | Current diagnostic state | Remaining evidence |
|---|---|---|
| T01 inventory/runtime | Partial; WSL CUDA discovery and synthetic smoke confirmed; CPU package SHA-256 confirmed | Reconcile exact model/release hashes, full approved manifest, placement logs, telemetry, host reserve. |
| T02 CPU | Diagnostic PASS at 4 threads default; workaround PASS at 8/16 threads; formal BLOCKED pending profile review | Sweep and repeated A/B; validate candidate profile in pinned CUDA-capable runtime; full controlled workload and placement. |
| T03 GPU | Synthetic smoke PASS (single repetition) | Repeated formal workload, actual layer placement and output correctness, resource telemetry. |
| T04 hybrid | Not run | Confirm requested 18 GPU layers and remaining CPU layers, memory and timings. |
| T05 repeatability | Pending | Diagnostic V03 sweep and formal repeated warm/cold samples; retain all timeouts. |
| T06 resources | Partial snapshots only | Enforce protocol reserves and collect required per-run peak/delta samples; comparable power/thermal state. |
| T07 output validation | Not run | Service prompt corpus and documented validation; benchmark token generation is not text correctness. |

## Proposed change to the formal manifest

Original protocol proposed 8 generation/batch threads. Keep it unchanged until reviewed. Evaluate the pending sweep (V03) and controlled A/B (V04); propose the chosen CPU thread count, affinity, GOMP_SPINCOUNT, polling, effective toolchain/runtime identity and per-mode settings. For comparisons hold other inputs constant; if per-mode tuning is selected, distinguish a controlled comparison from a best-tuned comparison. Keep original formal pp512/tg128, repeatability, correctness, telemetry and acceptance gates unless separately amended and approved. Diagnostic tg8 is deliberately not a substitute for formal measurements.

Record AC state and OMEN profile, thermal state, competing workload, model SHA-256, release package and binaries, actual OpenMP library version/location, effective environment, and UTC timestamp before formal execution. Host and guest storage/RAM are not additive. No custom scheduler, kernel change, global environment modification or driver patch is authorized.

Historical next step: capture V03 results and decide if V04/native Windows control is warranted. V04 is now complete (see update below); broader V03/native comparison remains optional pending owner review. Propose the final run manifest after that review. Do not close EXP-001 or advance the dependent baseline gate until the owner reviews the evidence.

## 0.1.5-draft evidence update (COMM-001)

The controlled V04 A/B diagnostic (three invocations per setting, fixed poll=0, CPU-only b13368, tg8, no warmup, 60 s cutoff) met its candidate mitigation gate at eight and sixteen threads. Eight-thread medians: 0.1685 vs 8.0268 t/s (47.628x); sixteen-thread controls timed out 3/3, treatment completed 3/3 (median 5.4767 t/s). Four-thread spin-zero median 9.1395 t/s was the highest measured cell median. The separate broader V03 sweep and formal EXP-001 acceptance remain pending; no universal scaling, confirmed mechanism or permanent policy claim. Evidence was reprocessed after a runner schema error (PROB-002); all original and derived checksums passed per operator. Raw evidence is retained on MAXIOMEN; this archive contains a transcription only.

## 0.1.6 checkpoint — 2026-12-21

45/45 synthetic samples, nine measured service blocks and 63/63 valid service requests collected; actual CPU/GPU/hybrid placement checks passed. Hybrid pp512 CV 10.69% exceeds the independent pp/tg threshold; shared-memory attribution remains OPEN. Operator verified 18 directory ledgers. See EXP-001_Results_20261221.md for the complete gate overlay, resource measurements, failures, and evidence limitations. No formal acceptance, final stack, universal tuning rule or cross-node inference claim. Earlier status text is historical and superseded by this checkpoint for current progress.
