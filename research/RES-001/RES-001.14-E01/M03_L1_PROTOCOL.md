# M03-L1 — Live inference baseline

## Prerequisite satisfied

M03 MAXIOMEN evidence E01-M03-20270101T032821543402Z.zip:
22 ZIP entries, CRC and all 21 manifest hashes verified; all ten source
hashes matched the reconstructed baseline (LF or Windows CRLF). 20 distinct
case IDs and full journals reconciled; all 20 verified objectives had
authorization before execution. P_A counts 4/16/20, no premature execution,
no unsupported assumptions. This is synthetic instrument conformance only.

## Hypothesis and method

Measure the unchanged live Qwen3-4B-Q4_K_M.gguf configuration against the
same preregistered M03 corpus, with synthetic observations. This isolates
semantic interpretation and the existing deterministic decision mechanism.
No experiment-only prompt, hidden labels, extra conversation history or
feedback is added; precise input and reply are captured through the P1
adapter. No Core source changes or new runtime dependencies.

One fixed model, one 20-case corpus, order randomized by seed 42, at most
two exchanges per case and 60 inference requests (5760 max generated tokens).
No retries; P1 transport circuit opens after three consecutive failures.
Continue to retain every eligible case in the denominator. Every error,
unsupported assumption, unnecessary clarification and invalid completion
remains in the report. On a transport deviation, preserve evidence rather
than rerunning automatically.

Use M03 source-hash and evidence prereflight. Require a single Qwen3-4B
model, server-reported n_ctx=2048, and the unchanged P1 adapter: temperature
0, seed 42, max_tokens 96, cache_prompt false. Model file hash and live
placement are not independently verified by this narrow endpoint check.
Use the historically recorded llama.cpp b13368 launch configuration;
do not start a second inference service if the verified one is active.

Record P_A(0/1/2), known slot and operation accuracy, missing-field detection,
unsupported assumptions, actual action correctness, result criteria, and
scripted acceptance cycles, stratified by initial request group. Also
score specificity of the existing deterministic questions (missing target,
missing measure, no context); unknown kinds are unscored. Record exact
payloads/replies, timing, token usage, actual transport attempts and
blocked requests. Missing token data is null. Separately track
measurement validity versus model success. A low P_A is not a failed
measurement. No inference threshold or policy improvement is claimed.

## Verification and acceptance

Four new offline tests validate the live transport harness: hidden reference
is excluded from the payload, question specificity, transport circuit and
denominator preservation, and valid measurement of systematically incorrect
inference. Only the new harness is tested; do not rerun M03 conformance.

Live gate: all 20 records, at most 60 requests, reconciled accounting, intact
archive, no transport errors. Report partial/deviation records if any gate
fails. Evidence: evidence/RES-001.14-E01/E01-M03-L1-<UTC>.zip. Keep raw
evidence local. Do not stage it. No policy, architecture or model change
until the owner and reviewer examine the live results.
