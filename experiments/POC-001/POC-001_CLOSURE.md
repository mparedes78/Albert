# POC-001 — Local Intent and Voice Interaction
## Final closure report

- Closure date: 2026-12-26
- Status: **CLOSED — DEMONSTRATED WITH LIMITATIONS**
- Scope: exploratory proof of concept on MAXIOMEN (Windows 11 + Ubuntu WSL2, 32 GB RAM, RTX 5070 Laptop 8 GB).
- Runtime baseline: H4.6-A-R1; H4.6-A-R2-R1 and H4.6-B are separate diagnostic benchmarks.
- Decision: close experimental iteration and retain findings for future AlbertIQ modules. This is not production acceptance or a distributed-system validation.

## Objective and hypothesis

Evaluate whether reusable, replaceable local components can transform human input into a structured intent, progressively resolve required information, obtain authorization, execute a bounded agent and return a result. A local language model is a candidate interpreter, not an execution authority. This POC provides exploratory evidence for feasibility, not proof of superiority over conversational systems.

## Outcomes and acceptance boundary

| Capability | Observed outcome | Qualification |
|---|---|---|
| CLI and temporary conversational context | Demonstrated | Multi-turn clarification and correction; no durable memory or identity |
| Local model inference | Demonstrated | Qwen3 through Windows Ollama; model failures handled without execution |
| Intent contracts and lifecycle | Demonstrated in fixtures and interactive examples | Direct and parameterized intents; generic validation separated from legacy agent dispatch |
| Hardware availability query | Demonstrated on target | Point-in-time measurements; RAM views are not additive |
| Public exchange-rate query | Demonstrated on target | External source; timestamps and availability matter |
| Public YouTube search | Demonstrated on target | Browser launch accepted; playback, selection and account access not verified |
| Native microphone capture and local STT | Demonstrated | Device and signal dependent; startup errors and transcription failures were observed |
| Spanish local TTS | Demonstrated using Piper | Synthesis and playback time measured separately; acoustic onset not measured |
| Active listening and end-of-utterance | Demonstrated experimentally | Not a continuously reliable background service or speaker-identification system |
| Voice authorization | Not accepted | Missed and ambiguous approvals; latest review had no accepted approvals or dispatch |
| Production security, reliability and distributed orchestration | Not evaluated | Outside POC acceptance scope |

Owner-reported console results include successful hardware and exchange-rate queries, public searches, spoken dialogue and individual voice interactions. Offline tests and controlled simulations are not substitutes for live end-to-end validation.

## Experimental results

### Local model comparison (H4.3-R1)

| Metric | Qwen3 8B | Qwen3 14B |
|---|---:|---:|
| Equivalent functional cases | 52/52 | 52/52 |
| Strict classifier authorization cases | 22/24 | 22/24 |
| Valid structured responses | 42/42 | 42/42 |
| Median classifier latency | 329 ms | 1,620 ms |
| Reported model size | 5.3 GB | 9.8 GB |

Qwen3 8B remains the provisional local candidate on this hardware. These bounded fixtures do not establish general language-model quality. H4.4 passed 18/18 synthetic lifecycle cases and 7/7 schema cases, without real agent execution.

### Spanish speech recognition (H4.6-A-R2-R1)

Paired sample: 18 utterances, CPU inference with four threads. WER is word error rate over the reference transcript.

| Metric | Parakeet | Canary |
|---|---:|---:|
| Exact matches | 13/18 | 13/18 |
| WER | 8.20% | 8.20% |
| Accepted intended approvals | 2/4 | 2/4 |
| False approvals on non-approval cases | 0/14 | 1/14 |
| Warm median inference | 146.36 ms | 226.61 ms |
| Warm p95 inference | 169.23 ms | 351.79 ms |
| Peak worker RSS | 959.0 MiB | 445.7 MiB |
| Model files | 640.49 MiB | 197.57 MiB |

Canary used explicit Spanish source and target language; Parakeet used automatic language recognition. For this small corpus, Parakeet offers lower latency with higher memory usage. Neither is accepted as a reliable standalone authorization mechanism. GPU inference and attributable VRAM were not measured.

### Short-utterance tuning (H4.6-B)

20 utterances processed across eight profiles (160 outputs). Exploratory candidate: trimming with 600/1100 ms margins.

| Metric | Baseline | Candidate |
|---|---:|---:|
| Exact matches | 14/20 | 15/20 |
| WER | 14.63% | 12.20% |
| Accepted intended approvals | 2/5 | 3/5 |
| Exact short affirmative cases | 0/3 | 1/3 |
| False approvals | 0/15 | 0/15 |
| Median inference | 143.20 ms | 73.17 ms |
| Median processing + inference | 155.79 ms | 83.69 ms |

Median processing + inference decreased by approximately 46.3%, excluding recording time. The run used fixed seven-second recordings; the candidate changes processing, not capture latency. Combined peak worker RSS was 1,031,741,440 bytes (approximately 984 MiB); no per-profile peak attribution is available. Some other gain/normalization profiles caused false approvals. The selected profile is only a benchmark candidate, not integrated into the runtime or independently validated. Small sample sizes preclude statistical generalization.

### Authorization and interaction

H4.5 simulations demonstrated isolated successful confirmations and synthetic dispatch. Failed captures, mistranscriptions, abandoned proposals and retries were also observed. The latest H4.6-A-R1 review recorded four attempted reviews, no approvals and no dispatch. It was interrupted; manual audibility review remained pending. Retain the deterministic action boundary: ambiguous recognition must not authorize execution. Written confirmation is the conservative interactive option. No voice biometric identity was implemented.

### Verification

The available workspace copies passed 446 core unit tests, nine Spanish STT benchmark tests and nine short-utterance benchmark tests (464 total across three separate suites). These were offline workspace tests, not a new MAXIOMEN test run or proof of live reliability.

## Reusable module handoff

These are candidate boundaries inferred from the implementation, not approved production APIs. Keep dependencies replaceable and separate language understanding from authorization.

| Candidate module | Existing POC assets | Retained lesson |
|---|---|---|
| Human interaction adapters | CLI, voice_conversation.py, active_conversation.py | Input transport independent from intent; visible readiness and transcription diagnostics |
| Audio capture and endpointing | Native Windows microphone workers and STT capture | Validate microphone signal; capture start/end distinct from semantic completeness |
| STT | stt_agent.py, parakeet_agent.py, parakeet_resident.py, parakeet_worker.py | Replaceable engines, explicit language where supported, bounded recognition and measured resources |
| Semantic interpretation and context | conversation_core.py, intent_engine.py | Preserve pending context; distinguish clarification, unsupported intent and complete request |
| Normalized intent and execution lifecycle | intent_contracts.py, intent_lifecycle.py | Parameter schemas and required fields, optional defaults, generic validation; no per-utterance special cases |
| Deterministic authorization | review_protocol.py | A confirmed proposal must be specific and unambiguous; do not route approval through unconstrained LLM output |
| Agent adapters | hardware_agent.py, research_agent.py, media_agent.py | Bounded capabilities; return actual outcomes and avoid claiming unverified side effects |
| Speech output | piper_agent.py, piper_worker.py | Separate synthesis, playback and response generation; no spoken decorative symbols |
| Evidence and diagnostics | Existing phase records, unit tests and JSON benchmarks | Record recognized text including rejected input and decisions locally; separate elapsed times and protect private content |

Preserve existing source, fixtures and diagnostics as historical research material. No new module implementations, interfaces, roadmap assignments, model deployments or runtime changes are part of this closure.

## Evidence index

The following supplied JSON artifacts support the closure. SHA-256 identifies the copies reviewed; no private transcripts or raw audio are distributed in this documentation package.
- `H43R1_results.json`: `f3c450f510c65dc3ee6cef02e2901b1fc36d3952640d39cc9d56335eec2cf8d3`
- `H44_results.json`: `89c8a2382b62a8aedaf480c10f7f7f7cd8f1a9916d5b0a893d3c2422580f777f`
- `H45R1_results.json`: `c7f27ca70f5777f5627abcb555f90c3044c4c39e0c14ee0e7bda630f9a59a6b6`
- `H45R3_results.json`: `11e69126eb09e9050b63e02d52413d3944c13014b6a4899e75838810546f07c4`
- `H45R3_retry_results.json`: `995ceaf48b61a3db4fc48d7fcdaacc8ffb37e6952504d43980ba2f020a170f63`
- `H45R4_results.json`: `d586b854332c333ad9face45df2d41a49938e6a6eaac4a6274ed558673649eaf`
- `H46AR1_results.json`: `24196fb072cf7d57fb5c39f708df7044fbb3b8232329eb217570660e38a6abab`
- `H46AR2R1_20261226_221232.json`: `66f93fd2405edede3e9288636122ace36144bb475ebe9eb81847b1656b396dbb`
- `H46B_20261226_222551.json`: `52a4adc50e66b3330dafbae6e5dbee3ba320bb692736de02dc8b9d5e5e34dc76`

## Final disposition

The exploratory objective was demonstrated with material limitations. Further tuning and generalization are deferred to future research or module implementation. This closure supersedes prior POC continuation notes, but does not alter EXP-002: its formal outcome remains INCONCLUSIVE (formal-20261222T110900918522Z; T03 and T05 PASS). No acceptance or release claim is made for AlbertIQ OS.
