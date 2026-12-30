# AlbertIQ Research — Computer Module: consolidated POC-001 research handoff

- Document ID: POC-001-HANDOFF-COMPUTER
- Revision: 1.0
- Date: 2026-12-26
- Research disposition: **POC-001 CLOSED — DEMONSTRATED WITH LIMITATIONS**
- Linked research: RES-002.12 — Human–Albert Interaction Protocol (registered; pending investigation, not implemented as a formal protocol)
- Destination: future "Computer" interaction module, inspired by the USS Enterprise computer
- Authority: architectural handoff and experimental evidence, not a module implementation authorization, API freeze, acceptance test pass, or release.
- Companion: [aggregate evidence and source hashes](../experiments/POC-001/POC-001_COMPUTER_EVIDENCE_INDEX.json).
- Historical closure: [POC-001_CLOSURE.md](../experiments/POC-001/POC-001_CLOSURE.md).

## 1. Executive finding and scope

POC-001 demonstrated a local vertical slice: a user can express a request by text or speech, an interpreter can propose a normalized intent, dialogue can resolve missing information, an independent boundary can require confirmation, existing agents can perform bounded actions, and Albert can return the actual result by text and speech. The slice is useful laboratory evidence, not a production assistant.

The core lesson is **the interaction protocol must be independent of human-like conversation, the speech model, the LLM, and the executor**. The user learns how to communicate efficiently with Albert; Albert learns to interpret the user through explicit context and preferences. Neither has to speak a rigid command language, and a routine operation need not become an extended chat. This is cooperative adaptation; autonomous learning, user recognition and durable personalization have not been demonstrated.

The registered RES-002.12 proposal should be the research reference when the owner schedules this work. It is independent of RES-003.09 interprocess/inter-node communication. The module would submit cognitive tasks to the rest of AlbertIQ through a separate boundary, not act as the DCOS kernel, scheduler, node membership manager or model runtime. The hypothesis that structured interaction outperforms unstructured dialogue remains untested in a controlled comparative study.

**Do not reopen POC-001 or advance roadmap priority from this document alone.** Distributed inference, heterogeneous execution, resource management and fault-tolerant distributed foundations remain the assigned research priorities. Reuse → Configure → Integrate → Extend → Build.

## 2. Experimental environment and evidence classes

MAXIOMEN: HP OMEN Slim, Intel Core Ultra 9 285H, 32 GiB-class RAM, NVIDIA RTX 5070 Laptop 8 GB, Windows 11 plus Ubuntu-24.04 WSL2. The tested architecture used Python in WSL, Windows native microphone and output adapters, a native loopback Ollama server, CPU Parakeet/Canary, and local Piper. Hardware and software are replaceable choices, not architectural prerequisites. No new hardware was needed.

Evidence classes throughout:
- **Owner target observation:** console output or direct owner observations from MAXIOMEN, not an independently witnessed execution.
- **Target diagnostic JSON:** supplied benchmark or dry-run records; synthetic dispatch is not a real effect.
- **Offline workspace validation:** automated tests on the available source copies; not a new target acceptance run.
- **Candidate / hypothesis:** future architectural decision, requires approval and defined acceptance criteria.
- **Not demonstrated:** no claim of production reliability, security certification, multi-node operation, verified music playback, account integration, persistent memory, speaker authentication, or comparative superiority over commercial assistants.

The first node-capability experiment (EXP-002) supplied a bounded collector and schema. Its formal outcome remains INCONCLUSIVE, run formal-20261222T110900918522Z: T03 and T05 PASS; T01, T02, T04, T06 and T07 INCONCLUSIVE. POC-001 did not change those gates or make a read-only diagnostic a formal capture. Three hidden-ancestor cgroup limits remained unknown in relevant snapshots; unknown must not be reinterpreted as unlimited.

## 3. Investigation chronology and reusable outcomes

This table summarizes the existing phase records; earlier "pending" statuses remain historical, not instructions to repeat the work.

| Phase | Investigation and outcome | Retain / limitation |
|---|---|---|
| A | Deterministic text intent, registry and hardware query using EXP-002. Successful target hardware smoke. | Fresh data; no double-counting host/guest RAM or matching GPU views. |
| B | Read-only Argentine dollar quote agent via DolarApi; owner-observed success, 36 target tests. | Bounded provider calls, source and update time; no fabricated or guaranteed values. |
| C | Public YouTube launch. Fixed commands could not interpret an arbitrary artist/title. | Public browser navigation only; no account access or playback verification. |
| D / D-R1 | Local Qwen classifier and structured proposals. WSL localhost refused connection although Windows Ollama existed; fixed native Windows loopback transport was integrated. | Constrain model output and independently validate; unavailable model is not authorization. |
| E / E-R1 | Windows SAPI exposed only en-US desktop voices; replaced with optional local Spanish Piper. Owner heard speech. | Separate TTS provider from text and playback adapters; no required external speech service. |
| F | WSLg/Pulse/FFmpeg fixed microphone capture and multilingual faster-whisper. Intermittent failures, one full confirmed dollar query with spoken response. | Distinguish capture failure, no speech and ASR error. |
| F-R1 | Adaptive energy endpoint with irregular buffered durations and partial phrases. | Not accepted for regular use; no proven root cause. |
| F-R2 | Fixed seven-second capture plus post-capture neural VAD. Some truncated PCM; successful approximate recognition and manually confirmed query. | Fixed duration useful as a baseline, not final UX. |
| F-R3 / R4 | Native Windows PortAudio/sounddevice input, per-device selection, Whisper Base versus Small, normalization and context. Misrecognition even with full-length valid PCM. | Separate transport from STT quality; low volume, misadjusted headset, silence hallucinations, near-full-scale peaks. |
| G / G1 | Sherpa-ONNX Parakeet probe and integration. Repeated correct Spanish commands after earlier Whisper struggles. | Candidate low-latency local CPU STT; not a statistically proven superiority result. |
| G2 / G2-R1 | Resident recognizer and adaptive endpoint worker; intermittent first capture failure. Explicit ready handshake improved repeated capture. | Prewarm model, display actual microphone readiness, preserve startup error reasons. |
| G3 | Hands-free foreground trial; capture errors returned to manual mode; not a continuously stable service. | Keep manual fallback; distinguish listening state from authorization. |
| G4 | Investigate spoken end-of-utterance independently of linguistic completeness. Prompt changes improved a small semantic probe but did not eliminate errors. | Pause is evidence of an utterance boundary, not proof of a complete intent. |
| H / H-R1 / H-R2 | Temporary multi-turn conversational core; invalid JSON, truncated output and failed action follow-ups; constrained/split interpretation improved results. | Preserve pending request on failure; separate action classification from natural-language reply. |
| H3.1 + fixes | Microphone + resident STT + dialogue; invalid homepage query and null query from model revealed parser issues; corrected within bounded scope. | Schema-valid absence versus missing or invalid parameters; do not coerce arbitrary records. |
| H3.2 / H3.3 | Spoken dialogue, push-to-talk, then explicit push-to-talk spoken confirmation experiment. | TTS rendering should not read CLI notation or decorative emoji; keep typed confirmation fallback. |
| H3.4 / R1 | Foreground name activation plus bounded follow-up; capability-aligned clarification after repetitive questions and promises of unsupported playback. | Addressed standby, bounded context, no speaker ID; request only genuinely missing parameters. |
| H4.1 / H4.2 | Qwen 8B versus 14B, normalized request chains, literal missing-slot resolution and topic change. | Compare functional outcome, latency, memory and strict classification separately. |
| H4.3 / R1 | Generic v2 typed parameter contract, schema generated from registry. | Prefer generic semantic contract over phrase-specific exceptions; wire validity is not semantic correctness. |
| H4.4 | Contextual lifecycle: draft, offer, correction, revision, expiry, one-shot consumption, independent authorization. | 18/18 synthetic lifecycle checks; existing executor still largely legacy query-bound. |
| H4.5 / R1 | Voice integration; clarification progress, evidence-bound market selection, default all dollar markets, natural spoken preview. | An already complete intent must not ask repeatedly for optional information. |
| H4.5-R2 | Decompose capture, inference, synthesis, playback and software onset proxies. | Response length affects playback duration; actual acoustic onset was not measured. |
| H4.5-R3 / R4 | Single bounded retry for missing/brief ambiguous review; diagnostic preview. One accepted synthetic dispatch but separate recovery attempt failed. | Never turn ASR ambiguity into consent; retain unchanged offer only within original deadline. |
| H4.6-A / R1 | Exact addressed "Albert, sí/no" review protocol; pre-routing STT diagnostics included rejected/ambient captures. | Latest target review 0 accepted and 0 dispatch across 4 review attempts. |
| H4.6-A-R2-R1 | Paired Spanish Parakeet vs explicitly Spanish Canary benchmark. | Equal aggregate word accuracy, different latency/resource/false approval trade-offs. |
| H4.6-B | Eight signal profiles on 20 paired utterances. | 600/1100 ms trim candidate improved metrics; amplification was not reliably beneficial. |
| H4.6-B-Runtime | Owner requested candidate integration after administrative closure. Opt-in trim plus adaptive capture support; 458 core tests passed. | Two live successful recognition examples; downstream LLM timeout and hardware collector guard failure. No new generalization or voice-authorization acceptance. |

See the original PHASE_* and BUG_* Markdown records under experiments/POC-001, and the indexed JSON evidence. All available phases are referenced in the companion index, with SHA-256 to identify the exact workspace copies. Existing project folders remain canonical for source and historical records.

## 4. Quantitative results

### 4.1 Model interpretation — use a small model where adequate

Same fixed case families: 24 classifier, 12 dialogue and 16 context opportunities per model. Strict/raw/authorized/equivalent metrics are intentionally different. These are target diagnostic JSON results, not an end-to-end audio comparison.

| Version | Qwen3 8B authorized equivalent (classifier) | Qwen3 14B authorized equivalent (classifier) | Median classifier 8B / 14B |
|---|---:|---:|---:|
| H4.2 | 23/24 | 24/24 | 310 / 1574 ms |
| H4.3 | 22/24 | 24/24 | 352 / 1766 ms |
| H4.3-R1 | 24/24 | 24/24 | 329 / 1620 ms |

H4.3-R1: both models reached 52/52 equivalent functional opportunities when classifier, dialogue and context outcomes are combined; both had 22/24 strict authorized classifier matches and 42/42 schema-valid structured responses. Wire expected-value accuracy was 24/24 for 8B and 22/24 for 14B. No transport errors in the model benchmark runs. Both used context 2048; reported loaded model size approximately 5.3 GB (100% GPU) versus 9.8 GB (37% CPU / 63% GPU). Thus 8B was preferable **for the measured scoped tasks on MAXIOMEN**, with about 4.9x lower median classifier latency at H4.3-R1, not for all possible dialogue.

The structured approach improved measured equivalence for 8B and made it comparable to 14B on this corpus. A larger model is not automatically the better system; a better contract, narrower decision, deterministic missing-field resolution and simpler response format may be cheaper and more reliable. No inference comparison with remote Azure models was conducted. Future provider interface should avoid assumptions about local Ollama, context window size or token count.

### 4.2 STT — paired model benchmark

H4.6-A-R2-R1: 18 paired seven-second mono PCM16 16 kHz utterances, one prompted speaker, same captured audio for both engines, CPU with 4 threads, sherpa-onnx 2.0.4 and NumPy 2.5.5. Parakeet TDT 0.6B v3 int8 auto-language; Canary 180M Flash int8 explicit Spanish source/target.

| Metric | Parakeet | Canary |
|---|---:|---:|
| Exact normalized matches | 13/18 | 13/18 |
| Word error rate | 5/61 = 8.20% | 5/61 = 8.20% |
| Intended approvals matched | 2/4 | 2/4 |
| False approvals on non-approval cases | 0/14 | 1/14 |
| Warm median inference | 146.36 ms | 226.61 ms |
| Warm p95 inference | 169.23 ms | 351.79 ms |
| Model load | 2580.91 ms | 983.49 ms |
| Peak worker RSS | 959.0 MiB | 445.7 MiB |

Parakeet retained as provisional recognition engine; Canary remains a lighter explicit-language alternative. No blanket conclusion about Spanish recognition quality or safety, no CUDA benchmark, no process-attributable VRAM. A single false approval is material regardless of a low WER. The natural-language review problem requires its own measurement.

### 4.3 STT — short utterance profiles

H4.6-B: 20 paired captures, 8 profiles, 160 decoding outputs, one speaker, one resident worker, 4 CPU threads; no action dispatch.

| Profile | Exact matches | WER | Intended approvals | False approvals | Median inference |
|---|---:|---:|---:|---:|---:|
| Baseline | 14/20 | 14.63% | 2/5 | 0/15 | 143.20 ms |
| Gain 2x | 14/20 | 17.07% | 2/5 | 1/15 | 141.39 ms |
| Gain 4x | 13/20 | 19.51% | 2/5 | 1/15 | 140.30 ms |
| Peak normalization | 13/20 | 19.51% | 2/5 | 1/15 | 141.69 ms |
| Trim 200/300 ms | 12/20 | 19.51% | 2/5 | 0/15 | 54.88 ms |
| Trim 400/600 ms | 14/20 | 17.07% | 2/5 | 1/15 | 60.25 ms |
| **Trim 600/1100 ms** | **15/20** | **12.20%** | **3/5** | **0/15** | **73.17 ms** |
| Gain 4x + trim 400/600 | 14/20 | 19.51% | 3/5 | 0/15 | 59.85 ms |

Selected candidate: trim only, 600 ms before / 1100 ms after estimated active samples, 20 ms energy frames, no gain. Median of per-case preprocessing plus inference: 155.79 → 83.69 ms (46.3% reduction); exclude fixed capture, LLM, authorization, action and speech playback. Exact short affirmative improved 0/3 → 1/3; deny exact 2/3 in both; silence hallucinations 0/2 in both. Combined worker peak RSS 1,031,741,440 bytes (~984 MiB), not per-profile. A zero false-positive count on 15 non-approval cases is not a guarantee. Initial benchmark was exploratory and selection and evaluation used the same corpus.

Runtime opt-in is `voice_conversation.py --stt-trim`. This uses the same margin/energy approach for variable-length captures, retains unmodified audio if no energy or decoder's one-second minimum would be violated, keeps gain unchanged and rejects the experimental voice-confirmation flag. Runtime defaults and active-conversation authorization path were not silently changed. Offline verification: 458 core tests (446 prior + 12 regression tests); 30 supplementary synthetic fixed-window equivalence checks, minimum runtime input respected. Two benchmark suites also independently passed 9 + 9 tests. These are separate suites, not one target execution or independent clinical-grade measurement.

### 4.4 Authorization and conversation

H4.4: 18/18 lifecycle fixtures, 7/7 schema-valid calls, zero transport errors, zero real agents. H4.5-R1 and R2: one synthetic dispatch each; R2 had a missed confirmation and required repeat. R3 normal session: one accepted review/fixture; separate recovery attempt: zero, ambiguous review revoked. R4: one accepted review and fixture, announcement interrupted by owner. H4.6-A-R1: ten transcribed captures, two offers, two ambiguity retries, two exhausted retries, zero accepted approvals, zero dispatch; session interrupted, manual audibility/action review pending. All diagnostic dispatches were simulated. Owner-reported actual actions in earlier POC phases are distinct.

Do not interpret a correct overall WER or a phrase like "Albert confirmó" as permission by default. Use exact normalized review grammar in the correct pending state, bind to the immutable proposal revision and identity, expiry and one-shot consume. Unknown/missing speech never implies approval; if the design permits one retry, retain the same proposal and original deadline; cancel on exhaustion/conflict. Written confirmation remains the recommended live POC path. Recognition of a name is routing, not authentication.

## 5. Post-closure runtime smoke — the major integration lesson

The owner requested use of the improved candidate rather than leaving the tests unused. On MAXIOMEN the following terminal observations were subsequent to the closure report:

| Stage | First request (open YouTube) | Second request (hardware availability) |
|---|---:|---:|
| Capture wall | 5272 ms | 6185 ms |
| Captured PCM duration | 4020 ms | 5360 ms |
| Decoder input duration after trim | 3020 ms | 4560 ms |
| Preprocessing | 1.089 ms | 1.997 ms |
| Resident transcription | 164 ms | 113 ms |
| Resident worker RSS | 890249216 bytes | 905322496 bytes |
| Recognized request | Correct | Correct |
| Dialogue | 45072 ms, UNAVAILABLE | 9144 ms, CONFIRM |
| Action outcome | No action | Typed confirmation; 215 ms AGENT_RESULT, collector stopped |

Piper completed announcement playback (10935 ms for the unavailable message and 6317 ms for the preview); these are response-dependent wall times, not engine startup or time-to-first-audible-speech.

The classification request uses a 45 s transport timeout. A later isolated call `infer_resolution(("Albert, abrir YouTube.",))` returned the correct complete zero-parameter media intent in 3.24 s. The initial failure was transient; exact Ollama timeout cause was not isolated. This later call is a classifier check, not a successful YouTube launch in that session.

Hardware diagnostic evidence: latest report status STOPPED, reason `guest-collector-rss-budget`, host_reason null. In the checked source, `hardware_agent.query_hardware()` imports and executes the EXP-002 collector in the same Python process. The collector's GuestGuard measures the process tree rooted at the current PID, with a 128 MiB max RSS. The resident Parakeet worker is a child of Albert and had about 850–863 MiB reported RSS in that session. This source behavior is consistent with the observed guard rejection; the exact rejected tree byte value was not supplied. The collector could not establish current measurements and correctly did not fabricate them.

In parallel Ollama reported Qwen3:8b loaded at 5.3 GB, 100% GPU, context 2048; NVIDIA returned 8151 MiB total, 7419 MiB used and 473 MiB free. The collector has a minimum 1024 MiB free-VRAM guard. This is a separate resource risk observed **after** the failed attempt; it is not the reason recorded for that attempt and totals should not be forced to add up.

The owner then stopped Qwen and executed the deterministic text-only hardware command without a resident STT child in that command's process tree; other background process state was not independently sampled. It succeeded (owner terminal): Windows 16.03 GiB available, WSL 14.73 GiB available, GPU free VRAM 5.55 GiB. Earlier isolated hardware smoke also succeeded. This joint removal of resident STT and LLM is a useful isolation test, not a controlled experiment that attributes every byte or proves multi-component recovery.

### Required lesson for the future design

- Maintain **per-component resource budgets** and explicit ownership/lifetime: capture worker, STT worker, model provider, TTS, agent executor; do not accidentally charge a resident recognizer to a short diagnostic task.
- Isolate a bounded agent into a separate process or equivalent scoped execution unit, account for parent orchestration separately, reconcile shared OS/provider resources and monitor the whole node in addition to per-task limits. Isolation itself must be validated (limits, cancellation, descendants, cleanup, resource attribution).
- Reserve resources and enforce scheduling/admission before launching work; let an independent scheduler decide whether to keep/unload a model, change placement, queue work or produce a truthful degraded response. A resource query can be needed precisely when the node is constrained; consider a separately justified minimal, read-only telemetry capability for such queries rather than weakening EXP-002's experimental safety guards.
- Distinguish admission failure, actual execution failure, timeout, unknown observation and user rejection. Use error codes in structured results; a user-friendly short message can also expose a reason and next step.
- No permanent fix, new process boundary, reduced EXP-002 thresholds, model migration or router was implemented/authorized in this handoff.

## 6. Candidate module architecture (not a final design)

The desired "Computer" is an interaction subsystem over the cognitive OS. It must work with text, voice, and future GUI; it must be useful with a small model and be able to replace that model with a different local or remote inference backend without changing the semantics of intents. It should not itself own the authoritative account credentials, hardware inventory, distributed task state or kernel drivers.

Conceptual pipeline:

```mermaid
flowchart TD
  A[Voice / CLI / GUI] --> B[Channel adapter and interaction session]
  B --> C[Interpretation and context resolution]
  C --> D[Versioned intent contract]
  D --> E{Required information present?}
  E -- No --> F[Clarification or correction]
  F --> B
  E -- Yes --> G[Capability and policy check]
  G --> H[Review / confirmation / authorization]
  H --> I[Authorized task submission]
  I --> J[Resource-aware scheduler and agent boundary]
  J --> K[Actual result / status / notification]
  K --> L[Channel-specific output rendering]
```

For spoken input, capture readiness, acoustic endpoint, transcript, addressing and semantic completeness are separate events. An utterance can end while an intent remains incomplete. For user who pauses at "I want to listen..." identify the incomplete intent and ask what they want to listen to; subsequent "Ramones" fills the missing value rather than starts an unrelated search. "I want Queen on YouTube" is already complete for a public search and should not require genre or title unless actually required by a chosen capability. Do not say it will play music when only search is available. "Dollar exchange rate" defaults to the supported market set; "dollar blue" specifies the market. Zero-parameter operations must not force a query-field prompt.

Suggested semantic stages to investigate (not a settled wire format):
1. Input event with channel/session metadata and explicit capture/recognition status, no credentials embedded.
2. Working intent with contract ID/version, required and optional typed fields, values/defaults, source provenance, completeness and unsupported/ambiguous disposition.
3. Proposal with revision, preview, authorization requirement, validity/expiry and bound requested effect; corrections revoke old proposal.
4. Independent policy decision plus authorization evidence bound to the same proposal and authenticated principal when one exists.
5. Authorized objective/task with stable identity and executor-bound scope; task ownership belongs to system, not interaction device.
6. Status and result with accepted/running/completed/failed/unknown/cancelled distinctions, source, freshness, actual effects and resource telemetry.
7. Output channel renders short speech or full structured text/GUI, without replacing facts or inventing an effect.

A natural conversation can be an available mode, but not a mandatory LLM turn for every operation. Consider deterministic handling for registered explicit intents and known missing-slot responses, while preserving exact same independent policy on both deterministic and model-assisted paths. POC split classifier currently can call the model even for simple operations; the timeout demonstrates potential value of investigating a cheaper path. No routing policy was changed here.

## 7. Assets and module boundaries for later reuse

| Responsibility | Existing implementation | What to keep / change later |
|---|---|---|
| CLI/voice session | albert.py, conversation.py, voice_conversation.py, active_conversation.py | Transport adapters, explicit states, typed fallback. Not a stable public API. |
| Windows native input | windows_mic_agent.py, windows_mic_worker.py, windows_endpoint_agent.py, windows_endpoint_worker.py, voice_endpoint.py | Bounded PCM capture, READY handshake, timeouts and endpoint diagnostics. Hardware/OS-specific adapter only; prefer abstract capture/endpoint contracts. |
| STT | stt_agent.py, stt_worker.py, parakeet_probe.py, parakeet_agent.py, parakeet_resident.py, parakeet_worker.py, stt_trim_profile.py (post-closure patch) | Whisper/Parakeet alternatives, persistent worker, explicit profile; evaluate language, device, latency and short utterances independently. |
| Semantic endpoint | utterance_probe.py | Linguistic completeness independent of estimated silence and capability/policy. |
| Interpretation/provider | intent_engine.py, conversation_core.py, benchmark_dialogue_models.py | Local Ollama loopback adapter, constrained provider output, split classification and bounded chat. Separate provider contract from execution policy; not tied to a model or host. |
| Working context | conversation_core.py, intent_contracts.py | Session-scoped evidence chain, default/required fields and clarification. Extend only after reviewing privacy and context semantics. |
| Intent registry / lifecycle | intent_contracts.py, intent_lifecycle.py, lifecycle_benchmark.py | Versioned declarative fields, validation, evidence binding, revisions, bounded retry, one-shot consumption. Generalize real dispatch beyond legacy query-only adapter without adding command-specific hacks. |
| Review / policy | review_protocol.py, CognitiveCore | Conservative explicit confirmation and independent checks. Identity, consent, account and capability policy belong to a deterministic authority; short ASR reply is not authenticated authority. |
| Capabilities | hardware_agent.py, research_agent.py, media_agent.py | Known read-only hardware/quote and bounded public navigation. Detach collector process boundary and make result state explicit. |
| Speech output | speech_agent.py, piper_agent.py, piper_worker.py, voice_format.py | Provider separation, local Spanish TTS, channel-specific rendering, completion vs actual audibility. |
| Evidence | voice_evidence.py, model/lifecycle benchmarks, Spanish STT and short-utterance benchmark folders, test_*.py | Privacy-protecting, bounded, reproducible reports and metrics. Preserve negative results. |

Interface reuse should be selective. Do not copy the POC working folder wholesale into a production module. Review dependencies, documented versions, testability and license obligations before reuse. Local paths, Windows process launching, 2048 LLM context, microphone index and fixed limits are environment configuration and should not leak into the semantic model.

## 8. Context, user adaptation and privacy

The current POC uses bounded session history and request chains; it does not know who Max is from voice, does not have authenticated YouTube access, and does not persist conversational memory for future sessions. Browser navigation can reuse an already signed-in browser session as determined by the existing browser, which is not proof of an authorized Albert account integration.

Research questions for Computer:
- Keep working intent state separate from conversation history, explicit user preferences, long-term knowledge, retrieved documents, operational credentials and execution audit. Context-window truncation should not erase an active contract's required fields or silently change a pending proposal.
- Explore optional, consented retrieval of prior conversations or curated summaries and preferences. Retrieval is an untrusted context source, not an authorization source or a guarantee of learning. Make provenance, scope, access, retention, deletion/correction and revocation explicit. Do not store every utterance by default. Reuse existing technology before designing a custom memory store.
- Evaluate how the user and system adapt through guided corrections and explicit preferences; investigate interruption handling and conversational turn-taking before inventing speaker recognition. Name/address detection was tried; distinguishing a conversation about Albert from a request addressed to Albert is deferred.
- Foreground listening experiments close the microphone during confirmation/rendering transitions depending on mode; the optimized manual voice entry point requires Enter. No background always-on service has been accepted. Visible/audible readiness and stop control are mandatory candidate UX requirements.
- Preserve diagnostic opt-in: --dry-run --review-debug --report can record ambient transcriptions and previews locally. Such JSON may contain private speech. Normal reports avoid raw audio, and default diagnostics should minimize personal text. Review before sharing. The supplied companion contains only aggregates, source digests and selected non-sensitive metrics, not raw transcripts, account identifiers or audio.

## 9. Proposed validation strategy when the module is authorized

Predeclare task corpus, independent held-out utterances, sample size, budgets, thresholds and stop conditions before changes; no thresholds below are approved as product gates just by this document.

| Dimension | Candidate evaluation |
|---|---|
| Speech capture | First-attempt READY and capture success, endpoint misses/false starts, silence and ambient rejection, multiple devices/speakers/accents/noise. |
| Recognition | Paired same-audio exact match, WER, semantic slot correctness, specifically short yes/no and names; compare fixed and adaptive; compare CPU/GPU profiles only on measured hardware. |
| Interpretation | Direct zero-parameter, parameterized, defaults, incomplete/multi-turn, correction, negation, topic switch, unsupported operation; distinguish schema vs semantic vs authorization correctness. |
| Context | Task completion and unnecessary clarification count, session expiry and recovery; controlled comparison structured vs unconstrained dialogue, no claim of superiority beforehand. |
| Review | Correct acceptance, false acceptance/rejection, exact offer/revision, timeout, cancellation, repeat/no pending, failed audio, permission boundary. Negative and ambiguous cases must never trigger automatic effects in the validated scope. |
| Execution | Mock versus real provider separated, file/account/network permissions scoped, idempotence, unknown outcome handling and failure reporting; actual results verified where feasible. |
| Latency | Report capture readiness, acoustic endpoint delay, capture wall, PCM duration, preprocessing, decoder, model first load vs warm/timeout, review wait/human time, agent, TTS synthesis, playback duration, measured acoustic onset when instrumentation allows. Use distributions (median/p95), not a single total. |
| Resources | Process-tree scope and per-component peaks vs whole-node reserves, GPU placement/model residency, concurrency/interference, cleanup, CPU utilization, shared-memory accounting, resource constrained cases. Compare isolated and concurrent workloads. |
| Portability | Same normalized intent and policy across channels and alternative providers; same task semantics without depending on native Windows, local GPU model or voice-only access. |
| Security and privacy | Consent/identity, session routing, ambient input, prompt injection/invalid model outputs, least privilege, authorization, opt-in diagnostics, retention, no sensitive public export. |

Do not double count nested timers, confuse PCM duration with wall time, infer actual acoustic onset from synchronous playback calls, or infer process VRAM from device-wide samples. Separate user effort (repetitions, clarifications, confirmation turns) from engine throughput. H4.6-B reduced processing by 46.3% on a short controlled corpus; it did not reduce end-to-end response time by 46.3%.

## 10. Reproduction reference and known operating commands

Owner environment: open Windows PowerShell, launch native Ollama if required and available, enter WSL2 in a separate terminal. Commands below describe the existing POC, not an instruction to run a new research campaign.

```powershell
ollama serve
# In another PowerShell:
wsl -d Ubuntu-24.04
```

```bash
cd /mnt/c/AlbertIQ/experiments/POC-001
python3 -B -m unittest -q
# Diagnostic text dialogue; requires local Ollama:
python3 -B conversation.py
# Experimental local voice with written confirmation, after runtime candidate installation:
python3 -B voice_conversation.py --device 1 --speak --metrics --stt-trim
# Active mode research diagnostic only; no real dispatch:
python3 -B active_conversation.py --device 1 --speak --metrics --dry-run --review-debug --report
# Deterministic, read-only resource query in isolation (close voice, unload Qwen with owner approval):
python3 -B albert.py "Albert, decime cuánta memoria y GPU tenemos disponible"
```

Device 1 is the owner's tested headset configuration, not a universal identity. Model readiness, RAM/VRAM conditions, provider versions, external service availability and OS permissions can change. Only run benchmark folders already installed; exact historical commands in their README records. No new test, provider setup, OS change or dependency acquisition is required to read this handoff.

## 11. Final disposition and backlog inputs

Keep the POC closed. Retain the final runtime candidate as optional exploration, without promoting it to validated production behavior. The strongest outcomes are modular local inference, bounded directed intent resolution, a reproducible STT comparison, explicit review, actual individual agents, and evidence of resource-interference failure. The latter is a research result, not a reason to hide the failure or raise budgets automatically.

When prioritizing the future module, bring these unresolved items to the owner for selection: scope and protocol of RES-002.12; context/identity and consent; typed capability and result contracts; resource-scoped agent execution and scheduler interface; capture/endpoint reliability and voice approval; end-to-end reproducible evaluation; optional model/provider interchangeability. These are handoff inputs, **not new backlog identifiers, schedules, or committed features**. Revisit system fundamentals first as specified in the project instructions.

The private original evidence, code and phase records remain available locally. This document and its aggregate companion consolidate what was actually learned and what must still be established, so the next Computer research can start from evidence rather than repeat POC-001.
