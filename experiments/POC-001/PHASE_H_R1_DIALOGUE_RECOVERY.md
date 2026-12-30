# POC-001-H-R1 — Local model format and dialogue recovery

## Observed target evidence

H target suite: 224/224 tests passed. Greeting and clarification
worked, but multi-turn music requests failed. A replay of "Quiero
escuchar música" / "¿Qué tipo de música?" / "Rock en YouTube"
through the original request returned done=false and malformed JSON
with repetitive text. The strict adapter correctly refused it;
however H discarded the active request and history on model errors
and authorization rejection. A separate owner-run comparison with
format json, shorter prompt, temperature 0.1, num_predict 128,
num_ctx 2048, repeat_penalty 1.15 and think=false returned done=true,
valid PROPOSE media.search, literal query rock. Reported load duration
3.265 s of 4.020 s total; prompt 97 tokens, evaluation 31 tokens
in 0.547 s. One successful comparison, not a general performance claim.

## Corrective approach

Use the owner-tested generic JSON format and options, concise Spanish
prompt, same strict local schema checks and fixed intent scope. Retain
last 12 bounded messages and send newest messages fitting 1800 UTF-8
content bytes to reduce context pressure (not an exact token budget).
If PROPOSE includes a bounded printable reply, discard that reply:
the application generates the exact confirmation preview. Unknown
intents, invalid query, malformed JSON, incomplete responses still
fail closed. If model labels a question CHAT in a music/hardware/quote
request chain, treat it as clarification to retain context; this is
a conservative domain heuristic, not general dialogue understanding.

On malformed/unavailable reply revoke any pending proposal without
discarding current user chain. Explicit "reintentar" repeats the same
bounded model input after a failure, not a dispatch; no automatic
retry. Failed authorization also retains pending request context,
but never retains authority to execute; user may clarify or cancel.
Existing request length, timeout, and confirmation remain. No changes
to agents, speech, core authorization, or EXP-002 formal outcome.
Model context remains transient, no transcript persistence.

## Tests and acceptance

Eight new offline regression tests: same-request explicit retry,
rejected-proposal recovery, revocation of prior confirmation,
CHAT clarification, retry control, model preview discarded, generic
JSON configuration and context budget. 232/232 offline PASS.
Target H-R1 inference smoke NOT RUN. Repeat the original rock
conversation and an unseen artist clarification, verify exact preview
and explicit consent/cancel, and induce invalid response only in
mock tests. A single successful direct Qwen response does not prove
stable production behavior; if repetition persists, compare a model
or decoding configuration as a separate experiment. No permissions
expanded and no direct model execution claims.
