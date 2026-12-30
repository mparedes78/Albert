# EXP-002 implementation status — 2026-12-22
Base: v0.1.7-draft. EXP-001 remains Accepted with Limitations; no repeat runs or revised conclusions.

| Milestone | State | Evidence |
|---|---|---|
| EXP-002 design | Approved to implement | Owner confirmation and design protocol |
| A — contract | Offline checked | 37 development tests; owner reported 37/37 on MAXIOMEN |
| B — adapters | Offline checked; target regression passed | 48/48 on MAXIOMEN including six decimal-temperature regressions |
| C1 — integration/readiness | Target readiness preview passed | 96/96 regression tests; evidence preflight-20261221T175142206642Z verified; 39 known, 3 unknown, 0 errors; formal gates NOT RUN |
| C2.1 — native resource monitor and process lifecycle | Target synthetic diagnostic PASS | 117/117 target regression; R1 verified-empty; c2-monitor-20261221T184951917573Z. Initial STOPPED evidence retained; see PHASE_C2_1_TARGET_RESULT.md |
| C2.2A — real Windows provider lifecycle | Target diagnostic PASS | 140/140 target regression; 7/7 real provider invocations with natural exit and verified cleanup; c2-provider-20261221T185952321014Z; see PHASE_C2_2A_TARGET_RESULT.md |
| C2.2B — single integrated diagnostic capture | Target diagnostic PASS after R2 | 172/172 target regression; c2-integrated-20261221T195637150341Z integrity PASS; 39 known, 3 unknown, no required missing/schema issues; initial STOPPED and R1 REVIEW retained; see PHASE_C2_2B_TARGET_RESULT.md |
| C2.2C-A — offline formal-runner review primitives | Target regression PASS | 190/190 target tests; triplet comparison, consumer freshness and synthetic scheduling; see PHASE_C2_2C_A_OFFLINE_REVIEW.md |
| C2.2C-B1 — private source extracts and replay | Target diagnostic PASS | 202/202 target tests; c2-integrated-20261221T201212366706Z integrity PASS; 14 references, 42 observations replayed, GPU identity consistent; see PHASE_C2_2C_B1_TARGET_RESULT.md |
| C2.2C-B2 — selected CLI version inventory | Target diagnostic PASS | 215/215 target tests; c2-integrated-20261222T063358336473Z; 3 CLI versions captured; see PHASE_C2_2C_B2_TARGET_RESULT.md |
| C2.2C-C1 — local privacy projection | Target local review PASS after R1 | 230/230 target tests; review-20261222T104615656844Z candidate integrity PASS; owner publication approval pending; see PHASE_C2_2C_C1_TARGET_RESULT.md |
| C2.2C-C2 — consolidated runner | Target regression PASS | 243/243 target tests; owner authorized initial formal attempt |
| C2.3-R1 — closing GPU sample window | Target regression PASS | 248/248 target tests; amended run completed |
| C2.2C — formal orchestration and acceptance evaluation | Completed with limitations | Three capture runner and gate evaluator exercised; incomplete provenance/identity/cancellation/privacy remain |
| C2.3 — formal execution | Completed INCONCLUSIVE; qualified reuse accepted by owner | formal-20261222T110900918522Z integrity PASS, 3/3 captures; initial STOPPED trial retained; see EXP002_FINAL_QUALIFIED_RESULT.md |
| EXP002-T01–T07 | T03 and T05 PASS; T01/T02/T04/T06/T07 INCONCLUSIVE | Owner approved Accepted with Limitations for exploratory reuse only |
| POC-001 | Active; hardware and exchange-rate target smoke PASS; public media works per owner; local LLM fallback offline tests PASS | 36/36 target tests after B; 73/73 target tests after D-R1; owner-observed public search worked after initial failure; 82/82 target tests after E; system voice failed, text fallback worked; 94/94 local after E-R1; owner heard Piper speech; 108/108 target after F; full conversational smoke passed per owner with intermittent capture failures; 121/121 local after F-R1; R1 target endpointing unreliable; 132/132 target after F-R2; fixed VAD worked with intermittent short capture; 147/147 target after F-R3; native headset capture stable in six attempts, recognition irregular; 157/157 local after F-R4; Small comparison pending; see experiments/POC-001/README.md |
| EXP-003 | Not started | Independent distributed research remains separate |

This additive status overlay supersedes only the EXP-002 design-status text in baseline roadmap/work-plan/decision/budget documents; it does not alter the approved protocol, budgets or baseline experiment gates. Synchronize the full project-wide documents in the integrated formal-runner checkpoint after target readiness review, preserving local edits. No new project release number assigned. No hardware purchase. No scheduler, remote node, inferencing or custom stack decision.

- POC-001-G: optional Parakeet diagnostic, 164 offline tests passed; target smoke pending. EXP-002 formal outcome unchanged.

- POC-001-G1: selectable Parakeet with manual confirmation, 171 offline tests passed; target integration smoke pending. EXP-002 formal outcome unchanged.

- POC-001-G2: optional session-resident Parakeet and native endpoint; 182 offline tests passed; target smoke pending. EXP-002 formal outcome unchanged.

- POC-001-G2-R1: BUG-G2-001 reproduced by owner; readiness correction and categorized errors, 188 offline tests passed; target retest pending. EXP-002 formal outcome unchanged.

- POC-001-G3: opt-in hands-free with local bounded audio, 198 offline tests passed; target smoke pending. EXP-002 formal outcome unchanged.

- POC-001-G4: acoustic versus semantic replay probe, 208 offline tests passed; target smoke pending. G3 stability unresolved, EXP-002 formal outcome unchanged.

- POC-001-H: isolated text conversational core, clarification and bounded context, 224 offline tests passed; target smoke pending. EXP-002 formal outcome unchanged.

- POC-001-H-R1: local model decoding correction and context recovery; 232 offline tests passed, target smoke pending. EXP-002 formal outcome unchanged.

### POC-001-H-R2 — split dialogue

H-R1 target retry failed. H-R2 separates plain text and minimal structured intent classification while retaining independent authorization. Offline tests: 243/243. MAXIOMEN model smoke: NOT RUN. EXP-002 formal outcome unchanged.

### POC-001-H3.1 — contextual voice input

H-R2 owner target report: contextual music sequence and public search launch accepted; 243/243 tests. H3.1 integrates existing resident Parakeet with the conversational state machine in explicit push-to-talk mode; typed action confirmation is retained. Offline tests: 251/251. Target H3.1 smoke: NOT RUN. No change to formal EXP-002 outcome. Persistent cognitive memory retrieval remains proposed for EXP-003.

### POC-001-H3.1-R1 — media classifier mismatch

Owner H3.1 target report: five valid captures/transcriptions, context and cancellation verified, classification intermittent. Direct Queen diagnostic returned an incompatible homepage intent and search query. R1 repairs only the verified public-media mismatch under the unchanged authorization policy. 261/261 offline tests. Target retest NOT RUN; H3.1 ten-turn acceptance remains pending. EXP-002 unchanged.

### POC-001-H3.1-R2 — non-action null query

Owner H3.1-R1 target report: Queen search accepted after confirmation. Five generic-music classifier calls returned two empty-string and three null queries; the null variants failed. R2 normalizes both absent-query forms exclusively for unrecognized intent. Offline 267/267. Target retest NOT RUN. EXP-002 unchanged.

### POC-001-H3.2 — spoken dialogue

Owner H3.1-R2 target scenario passed: greeting, clarification, contextual public search and typed confirmation. Ten-turn acceptance remains pending. H3.2 adds optional synchronous Piper conversational output. 275/275 offline tests; target audible output NOT RUN; spoken confirmation and continuous capture remain pending. EXP-002 formal outcome unchanged.

### POC-001-H3.3 — explicit spoken confirmation

Owner H3.2 report: 275/275 tests; contextual public search and completed Piper playback calls. H3.3 adds optional, explicit adaptive push-to-talk confirmation; exact affirmative only, cancellation on uncertainty. Offline 285/285. Target voice confirmation NOT RUN. No speaker authentication or background capture; EXP-002 unchanged.

### POC-001-H3.4 — foreground active listening

H3.3 owner reported successful voice confirmation; no detailed target transcript provided. H3.4 integrates bounded automatic listening, local name activation in standby, contextual follow-ups, explicit addressed confirmation, and one transient capture rearm. Offline 303/303; target active listening NOT RUN. No permanently open microphone, speaker authentication, or new agent scope. EXP-002 unchanged.

### POC-001-H3.4-R1 — capability-aligned media clarification

Owner H3.4 target report: automatic listening and contextual turns operated; unsolicited song suggestion and unresolved reference caused a request-chain reset. R1 adds a system-owned media slot and truthful search-only clarification. Offline 312/312; target retest NOT RUN. Listening and agent authorization unchanged. EXP-002 unchanged.

### POC-001-H4.1 — model comparison precursor

Owner reports working active listening but intermittent intent and topic-switch interpretation. H4.1 isolates Qwen3 8B/14B with fixed text classifier and dialogue cases, model residency checked sequentially and no agent execution. Offline 324/324. Target model comparison NOT RUN; not a formal EXP-003 result. EXP-002 unchanged.

### POC-001-H4.2 — contextual intent resolution

H4.1 owner A/B report completed: 8B authorized 17/24 and dialogue 6/12;
14B authorized 20/24 and dialogue 10/12 (strict). H4.2 introduces versioned
intent contracts, missing-query state, narrow descriptor normalization and
explicit topic switches without expanding authorization or agent scope.
Offline 335/335. MAXIOMEN comparative and voice retests NOT RUN. Existing
context and resource budgets unchanged; EXP-002 formal outcome unchanged.

### POC-001-H4.3 — generic intent contracts

H4.2 owner report: 8B 51/52 and 14B 52/52 equivalent functional cases;
both 28/28 dialogue/context; median classifier 310 and 1574 ms. H4.3
introduces typed parameter objects and a registry-driven resolver with
synthetic multi-slot extensibility tests. The production agent API and
authorization remain unchanged behind a compatibility adapter. Offline
349/349; MAXIOMEN v2 comparison and voice retest NOT RUN. EXP-002 unchanged.

### POC-001-H4.3-R1 — constrained output

H4.3 target: Qwen3 8B 50/52 and 14B 52/52 equivalent functional cases;
both passed 28/28 dialogue/context. Two 8B malformed results. R1 generates
a classifier JSON Schema from the registry and keeps local validation,
compatibility, authorization and resources unchanged. Offline 361/361;
MAXIOMEN schema generation / inference retest NOT RUN. EXP-002 unchanged.

### POC-001-H4.4 — Contextual intent lifecycle

H4.3-R1 target benchmark met its bounded acceptance criteria: both models
52/52 equivalent functional opportunities and 42/42 valid constrained calls;
8B median classifier 329 ms vs 14B 1620 ms. H4.4 adds revisioned drafts and
one-shot offers with deterministic registry-driven slot correction. Offline
378/378 tests passed; 18-turn synthetic-dispatch target smoke pending.
No change to formal EXP-002 outcome or RES-002.12 research status.

### POC-001-H4.5 — Voice interaction integration

H4.4 owner lifecycle benchmark passed 18/18 turns, 7/7 schema calls, zero
transport errors and no actual agent execution. H4.5 integrates addressed
voice corrections/cancellation, revision-bound confirmation, playback-failure
revocation, optional simulated execution and bounded local metrics.
Offline 390/390. Voice target dry-run and subsequent real-agent smoke NOT RUN.
EXP-002 outcome and RES-002.12 research scope unchanged.

### POC-001-H4.5-R1 — Contextual progress and voice rendering

H4.5 owner-reported live failures: refused confirmation (observed transcription
"Albert confirma"), repeated unnecessary quote clarifications, emoji read
aloud. R1 adds evidence-bound optional quote market with default all,
deterministic clarification/progress limits, fresh intent isolation, exact
addressed confirmation variants, local-only dry-run diagnostics and spoken
channel rendering. Offline 408/408 tests; generated schema validated.
Expanded 24-turn lifecycle and voice target retests NOT RUN. EXP-002 unchanged.

### POC-001-H4.5-R2 — Voice latency decomposition

Corrects interpretation of combined speech wall time by separately measuring
Piper synthesis, WAV duration, native playback call and software preparation
milestones. Acoustic onset remains unmeasured. Offline 417/417 tests passed;
MAXIOMEN timing smoke NOT RUN. No change to model, authorization, or formal
EXP-002 outcome. See POC-001 phase documentation.

### POC-001-H4.5-R3 — Bounded confirmation recovery

H4.5-R2 owner run demonstrated timing decomposition but required repeating
a complete request after a NO_SPEECH review. Functional acceptance not met.
R3 preserves the same valid offer for one bounded review retry; no automatic
dispatch or deadline extension. Offline 426/426 tests passed; target
dry-run NOT RUN. Recognition root cause remains unverified. EXP-002 unchanged.

### POC-001-H4.5-R4 — Unknown review fragments and opt-in diagnostics

R3 target normal path passed in dry-run; deliberate recovery failed when ASR
returned an unknown short word ("tři"). R4 permits a bounded single-word
fragment reprompt, repeats the pending validated proposal, and persists
opt-in dry-run review diagnostics in JSON at owner request. Explicit
confirmation authorization and expiry unchanged. Offline 434/434 passed;
target dry-run NOT RUN. No formal EXP-002 status changes.

### POC-001-H4.6-A — Natural addressed confirmation

R4 owner dry-run normal path passed; interrupted announcement explained
missing completed result turn. Target unknown-fragment recovery still
pending. H4.6-A introduces versioned addressed affirmative grammar,
natural explicit choices and interruption-aware evidence; deterministic
authorization, expiry, revision and dispatch constraints remain.
Offline 442/442 passed; MAXIOMEN target dry-run NOT RUN. H4.6-B policy
review deferred. No changes to EXP-002 formal outcome.

### POC-001-H4.6-A-R1 — Pre-routing STT diagnostics

Owner identified an observability gap for non-addressed utterances.
Dry-run review-debug now traces all completed captures and routes, with
opt-in bounded capture_debug JSON in addition to review_debug. Default
privacy and authorization remain unchanged. Offline 446/446 passed;
MAXIOMEN validation pending. EXP-002 formal outcome unchanged.

### 2026-12-26 POC-001 closure and post-closure integration observation

POC-001 [CLOSED — DEMONSTRATED WITH LIMITATIONS](../experiments/POC-001/POC-001_CLOSURE.md); [Computer handoff](ALBERT_COMPUTER_MODULE_RESEARCH_HANDOFF.md) incorporates 18-paired STT comparison; 20-paired short-utterance benchmark; optional H4.6-B runtime 458/458 workspace core tests, 9+9 separate diagnostic tests and 30 supplementary synthetic equivalence checks. Two live correct recognitions do not establish stable integrated execution. The hardware agent guard stopped with guest-collector-rss-budget under resident STT; isolated query later passed with Qwen stopped. See [PROB-006](problems/PROB-006_POC_Resource_Scope_Interference.md). Voice approval/continuous listening/playback not accepted; EXP-002 formal INCONCLUSIVE, scoped exploratory reuse unchanged. EXP-003 remote inference remains not started; earlier memory retrieval suggestions do not redefine that ID. Prior POC Active/pending statuses above are historical. No new test or implementation in this document.
