# POC-001-H3.4-R1 — Capability-aligned media clarification

## Target observation

H3.4 owner report showed automatic listening, contextual follow-ups and Piper playback. A music request asked for genre; when the owner said Queen, Albert suggested an unsolicited song and promised possible playback. The subsequent reference ("reproducí eso") did not resolve and the bounded request chain reset. The agent can open public YouTube results, not verify playback. Full acceptance remains pending.

## Objective and hypothesis

Keep the current foreground listening and authorization policy unchanged. Use a system-owned media clarification slot rather than an LLM-authored track suggestion. A short literal response after that prompt can populate the search query without another model call. Hypothesis: the observed Queen sequence can proceed to a truthful search preview while avoiding repeated clarification and invented titles.

## Implementation and constraints

- A missing or rejected media proposal in the supported music context produces an explicit capability statement and a fixed question requesting artist, genre or song.
- Only a current, explicitly opened media slot can resolve a short literal answer; interrogatives, incomplete references, common command/control words and unsupported parameters are rejected. The existing query and user-evidence authorization checks are reapplied. The proposal still requires the existing explicit confirmation.
- The slot is cleared on resolved proposal, expiry, cancellation or discard. Bare references such as "eso" cannot become a search query. There is no assistant-suggestion reference resolution in this patch; the assistant is not an authorization evidence source.
- General chat and other clarification prompts explicitly describe the current public YouTube search capability, not playback. Free-form model responses may still be imperfect. No new media agent, account access, playback control or recognition/identity changes.
- Existing four-turn request chain cap remains; unclear turns can still require reformulation. The targeted literal slot avoids unnecessary extra turns for the observed case.

## Acceptance and evidence

312/312 offline tests passed (nine new tests). Three existing regression expectations were updated for the deliberate deterministic media clarification path, and a prior null-query fixture now isolates the short literal slot. Tests cover exact Queen follow-up, no invented title, no model call for literal slot resolution, negation/private scope, incomplete references, expiry/discard and unaffected chat. Replay the owner scenario on MAXIOMEN with H3.4 active listening: request music, answer Queen, observe a search proposal, explicitly confirm or cancel. Target retest NOT RUN. Native audio, model and playback performance unchanged in implementation; actual resource/latency effect unmeasured. No change to EXP-002 formal outcome.
