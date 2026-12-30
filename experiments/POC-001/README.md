# POC-001 — AlbertIQ Cognitive Assistant 0.1 (text-first)

## Objective and hypothesis

An authorized text intent can be dispatched to a replaceable agent which
executes a read-only provider, verifies a fresh result, and returns an honest
Spanish response. This is the initial user-visible vertical slice of DCOS,
not a distributed runtime or an AI-native OS implementation.

## Requirements and scope

- Three intended commands: hardware availability, dollar exchange rate,
  and the owner's named YouTube playlist. Hardware and exchange-rate agents are implemented; public music launch
  is implemented as a distinct intent. Personal playlists remain disabled.
- Use the owner-approved qualified EXP-002 baseline, no schema change,
  no historical resource value substituted for current availability.
- No arbitrary shell/command execution, model load, purchase, service,
  installation, privileged action or configuration change. External network
  access by the research agent is limited to its fixed HTTPS endpoint.
  The public music agent requests one fixed YouTube URL through Windows,
  without reading the browser session. Phase D additionally permits
  validated literal public YouTube search terms from the user's request;
  classification itself uses only local loopback Ollama.
- Text-only deterministic intent baseline, with opt-in local LLM fallback.
  Reuse existing Python/EXP-002 collector in the same process. The collector
  retains its 60 s deadline/128 MiB per context and reserve guards. New
  POC overhead has not yet been measured on MAXIOMEN; no performance claim.
- The hardware agent only queries the validated MAXIOMEN Windows/WSL context,
  separates Windows and WSL RAM and uses guest GPU observations without
  double-counting host/guest device views. Require known, unique, fresh data,
  resolved backing and a successful locally sealed diagnostic.
- Evidence written to a new owner-private POC-001 directory; no mutation of
  EXP-002 formal evidence. Never print private snapshots or source data.

## Architecture

Text -> deterministic intent -> CognitiveCore -> registered agent -> verified
result -> Spanish response. A small registry controls action dispatch. Future
model intent classification must produce typed requests, not executable shell
text. Future audio boundary will be interchangeable STT/TTS, not coupled to
the agent registry.

## Test and target acceptance

The initial 17 development unit tests cover exact target intents, ambiguity, mutation refusal,
unknown/missing agent, typed dispatch and failure, CLI negative path, fresh
resource summaries, stale/future/unknown/duplicate observations, unresolved
GPU and double counting. No real hardware was accessed in these tests. Phase B adds 19 offline tests
for quote validation, HTTP bounds, dispatch and failure paths (36 total).
Phase C adds 10 offline media tests (46 total). Phase D adds 19 offline
classification and policy tests (65 total). Phase D-R1 adds eight native
transport offline tests (73 total). Phase E adds nine offline speech
output tests (82 total). Phase E-R1 adds 12 offline Piper/PCM/transport
tests (94 total). Phase F adds 14 offline explicit microphone and
transcription tests (108 total). Phase F-R1 adds 13 endpoint, capture
lifecycle and auto-confirmation tests (121 total). F-R2 adds 11 offline
fixed-capture/VAD metadata tests (132 total). F-R3 adds 15 offline
native microphone, greeting and brief speech tests (147 total). F-R4
adds ten offline ASR option and public homepage tests (157 total).
Run:
```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v
python3 -B albert.py "Albert, decime cuánta memoria y capacidad de GPU tenemos disponible"
```
Hardware target smoke passed as reported by the owner (see PHASE_A_TARGET_RESULT.md).
Hardware expected result: real current host and guest available RAM,
guest free dedicated VRAM, and a truthful reason if a guard or freshness
check stops the query. No claim of success before target evidence.
Interactive: `python3 -B albert.py --interactive`. Optional local model and
speech output: `python3 -B albert.py --llm --speak --interactive`.
To select Piper after explicit setup, add `--voice piper`. To activate
manual microphone capture in interactive mode, add `--mic`; see
PHASE_F_SPEECH_TO_TEXT.md. F-R1 introduces adaptive endpoint detection,
optional `--voice-auto` for explicit read-only requests and `--metrics`;
see PHASE_F_R1_ADAPTIVE_CAPTURE.md. F-R2 restores a fixed 7-second
window with neural post-capture VAD as default after unstable energy
endpointing; see PHASE_F_R2_NEURAL_VAD.md. F-R3 adds opt-in native Windows
microphone capture, greeting-aware read-only policy and brief speech.
See PHASE_F_R3_NATIVE_MIC.md. F-R4 adds optional multilingual Small,
same-audio model comparison, bounded gain/context and the distinct
public YouTube launch intent; see PHASE_F_R4_STT_COMPARISON.md.

## Next increments (owner-approved concept, details to review)

1. Research agent: implemented using the documented DolarApi endpoint.
   See PHASE_B_RESEARCH_AGENT.md. Real target HTTP smoke passed; see PHASE_B_TARGET_RESULT.md.
2. Media agent: public video launch worked as reported by owner;
   No specific account, no personal playlist access or confirmed autoplay.
   See PHASE_C_MEDIA_AGENT.md.
3. Local model-intent interpreter implemented as an opt-in Ollama fallback.
   See PHASE_D_LOCAL_INTENT_ENGINE.md. Live model smoke pending.
4. Optional Windows speech synthesis implemented with --speak; target
   audio validation pending. Microphone input/STT is implemented as explicit capture with --mic;
   real recognition and full turn validation remain pending.
   See PHASE_E_SPEECH_OUTPUT.md. E-R1 adds optional CPU Piper Spanish
   synthesis independent of Windows voices, selected with --voice piper;
   see PHASE_E_R1_PIPER.md.
5. Logical-node distribution and cognitive-task recovery. Independent
   physical nodes, inference partitioning and custom kernel remain separate
   later experiments, not implied by this POC.

## Limitations

The default parser matches a narrow set of Spanish tokens. The optional
local LLM fallback proposes typed intents but its real semantic performance
is not yet validated. No conversation memory, autonomous reasoning or
general agent is implemented. The EXP-002 hardware result is a sampled observation, not a
resource reservation or a proof of continuous availability. Its prior
qualified acceptance limits remain in force. No claim of autonomy, distributed operation or validated model quality.
Optional speech output requires an installed Spanish Windows voice;
actual audio and microphone input are not yet validated.

## Phase G — Alternative ASR probe

See PHASE_G_PARAKEET_PROBE.md. Optional isolated Parakeet diagnostic only; no agent dispatch.

## Phase G1 — Selectable Parakeet engine

See PHASE_G1_PARAKEET_INTEGRATION.md. Fixed capture and manual confirmation only.

## Phase G2 — Resident ASR and endpoint

See PHASE_G2_RESIDENT_ENDPOINT.md. Opt-in resident mode and experimental native energy endpoint; confirmation unchanged.

## G2-R1 — Native capture readiness

See BUG_G2_001_CAPTURE_READINESS.md. Explicit microphone readiness and stage-specific errors.

## Phase G3 — Opt-in hands-free listening

See PHASE_G3_HANDS_FREE.md. Local bounded listening windows, manual authorization, no always-on service.

## Phase G4 — End-of-utterance replay

See PHASE_G4_UTTERANCE_ENDPOINT.md. Diagnostic only; agents and hands-free implementation unchanged.

## Phase H — Text conversational core

See PHASE_H_CONVERSATIONAL_CORE.md and run conversation.py. Session-only context, explicit action confirmation.

## Phase H-R1 — Dialogue recovery

See PHASE_H_R1_DIALOGUE_RECOVERY.md. Generic JSON transport, strict validation and explicit recovery with local context.

### H-R2: split conversational text and action proposals

Run `python3 -B conversation.py` after applying H-R2. See [PHASE_H_R2_SPLIT_DIALOGUE.md](PHASE_H_R2_SPLIT_DIALOGUE.md). Target validation remains pending. Explicit confirmation is required for every agent proposal.

### H3.1: contextual voice input

Run `python3 -B voice_conversation.py --device 1 --metrics` for the push-to-talk experiment. The reply remains text and action confirmation is typed. See [PHASE_H3_1_VOICE_CONVERSATION.md](PHASE_H3_1_VOICE_CONVERSATION.md).

H3.1-R1 corrects the observed public media homepage/search classifier mismatch without changing the voice bridge. See [BUG_H3_1_001_MEDIA_CLASSIFICATION.md](BUG_H3_1_001_MEDIA_CLASSIFICATION.md).

H3.1-R2 normalizes JSON null only for an unrecognized intent, enabling clarification without changing authorization. See [BUG_H3_1_002_NULL_QUERY.md](BUG_H3_1_002_NULL_QUERY.md).

### H3.2: spoken conversational replies

Run `python3 -B voice_conversation.py --device 1 --speak --metrics` with the established local Piper runtime. Confirmation remains typed. See [PHASE_H3_2_SPOKEN_DIALOGUE.md](PHASE_H3_2_SPOKEN_DIALOGUE.md).

### H3.3: explicit spoken confirmation

Use `python3 -B voice_conversation.py --device 1 --speak --voice-confirm --metrics`. Enter during the confirmation prompt records one yes/no utterance; ambiguous or failed capture cancels. See [PHASE_H3_3_VOICE_CONFIRMATION.md](PHASE_H3_3_VOICE_CONFIRMATION.md).

### H3.4: foreground active listening

Run `python3 -B active_conversation.py --device 1 --speak --metrics`. Name activation is required in standby; follow-up window 30 seconds; explicit addressed voice confirmation within 20 seconds. Stop with "Albert, deja de escuchar" or Ctrl+C. The previous push-to-talk entry point remains available. See [PHASE_H3_4_ACTIVE_LISTENING.md](PHASE_H3_4_ACTIVE_LISTENING.md).

H3.4-R1 adds capability-aligned media clarification and a bounded literal search slot. The active listening command is unchanged. See [BUG_H3_4_001_MEDIA_CLARIFICATION.md](BUG_H3_4_001_MEDIA_CLARIFICATION.md).

### H4.1: local model comparison

With Albert closed and native Ollama running, execute `python3 -B benchmark_dialogue_models.py --repetitions 2`. The fixed synthetic A/B test uses installed Qwen3 8B/14B sequentially without executing agents. See [PHASE_H4_1_MODEL_COMPARISON.md](PHASE_H4_1_MODEL_COMPARISON.md).

### H4.2 — contextual intent resolution

Versioned intent contracts, literal missing-query resolution, bounded correction
and explicit topic switching. See PHASE_H4_2_INTENT_RESOLUTION.md.
Run `python3 -B benchmark_dialogue_models.py --repetitions 2` for the expanded
no-agent A/B benchmark (24 classifier, 12 baseline dialogue, 16 context turns
per model). Live acceptance remains pending. Default Qwen3 8B is unchanged.

### H4.3 — generic intent contract engine

The v2 model record uses an intent and a typed parameter object. The registry
drives required/optional fields, defaults, validation and missing-slot
clarification. Existing agents remain behind the legacy query-only adapter.
See PHASE_H4_3_GENERIC_INTENT_CONTRACTS.md. Run
`python3 -B benchmark_dialogue_models.py --repetitions 2` for the same 52
functional opportunities per model plus the v2 wire score. Target retest pending.

### H4.3-R1 — constrained classifier output

Generate the JSON Schema from the intent registry for the conversational
classifier. Missing slots remain legal and authorization remains independent.
Run the same A/B benchmark; inspect CONTRATO and V2 separately. See
PHASE_H4_3_R1_CONSTRAINED_OUTPUT.md. Target retest pending.

### H4.4 — Contextual Intent Lifecycle

Generic draft/offer revisions, deterministic literal correction and one-shot
confirmation. Existing real agents retain their query-only dispatch adapter.
See [phase design/results](PHASE_H4_4_INTENT_LIFECYCLE.md).
Run `python3 -B -m unittest -q`, then `python3 -B lifecycle_benchmark.py`
with native Ollama available. The target smoke never runs real agents.

### H4.5 — Voice interaction integration

The active frontend now handles addressed corrections and cancellation using
the H4.4 lifecycle. First test safely with
`python3 -B active_conversation.py --device 1 --speak --metrics --dry-run --report`.
The report contains bounded local numeric metrics and categories only; audio,
transcripts and query parameters are not saved. See PHASE_H4_5_VOICE_INTERACTION.md
for the scripted target acceptance protocol. Live validation pending.

### H4.5-R1 — Contextual progress and voice rendering

Optional evidence-bound quote market selection (default all), registry-owned
clarifications, bounded unresolved progress, exact addressed confirmation
variants and spoken-channel rendering. Run offline tests and the expanded
24-turn `lifecycle_benchmark.py`, then voice dry-run using `--review-debug`
for local confirmation diagnostics. See PHASE_H4_5_R1_CONTEXT_AND_VOICE.md.
MAXIOMEN retest pending.

### H4.5-R2 — Voice latency decomposition

See [PHASE_H4_5_R2_VOICE_LATENCY.md](PHASE_H4_5_R2_VOICE_LATENCY.md).
The active voice report now identifies synthesis, WAV duration, native
synchronous playback, and software preparation proxies separately. Actual
time to first audible output remains unmeasured. Target dry-run:

```bash
python3 -B active_conversation.py --device 1 --speak --metrics --dry-run --review-debug --report
```

Reports use the h45r2- prefix; no raw audio or transcript is persisted.

### H4.5-R3 — Bounded confirmation recovery

See [PHASE_H4_5_R3_CONFIRMATION_RECOVERY.md](PHASE_H4_5_R3_CONFIRMATION_RECOVERY.md).
A missing or narrowly ambiguous review capture can be retried once without
recreating the proposal or extending its original expiry. Unrelated or
conflicting speech revokes it. Reports use prefix h45r3- and distinguish
capture status, review decisions and dispatch. Target smoke pending.

### H4.5-R4 — Review fragment recovery and opt-in review debug

See [PHASE_H4_5_R4_REVIEW_DIAGNOSTICS.md](PHASE_H4_5_R4_REVIEW_DIAGNOSTICS.md).
Unknown single-word Unicode review fragments can request one retry of the
same proposal, without relaxing affirmative authorization or expiry.
The owner-requested --dry-run --review-debug --report combination now
saves review transcripts, capture reason, proposal preview and decision in
the local h45r4- report. This overrides the prior console-only diagnostic
behavior for this explicit opt-in only; normal reports exclude review text.
Review the diagnostic JSON before sharing.

### H4.6-A — Natural addressed confirmation

See [PHASE_H4_6_A_CONFIRMATION_PROTOCOL.md](PHASE_H4_6_A_CONFIRMATION_PROTOCOL.md).
The active review protocol now states the full validated proposal and
offers "Albert, sí" / "Albert, no"; additional exact addressed positives
are allowed, with full-transcript validation. No confirmation bypass.
Dry-run report prefix h46a-, with optional review-debug text and explicit
interrupted announcement status. Target smoke pending.

### H4.6-A-R1 — Pre-routing STT diagnostics

See [PHASE_H4_6_A_R1_STT_DIAGNOSTICS.md](PHASE_H4_6_A_R1_STT_DIAGNOSTICS.md).
With --dry-run --review-debug, [stt-debug] shows every completed capture
(including non-addressed speech and missing recognition) before filtering.
With --report, h46ar1- reports add bounded capture_debug records.
Inspect locally before sharing because ambient transcript text may be
present. Normal mode retains existing privacy and authorization.
