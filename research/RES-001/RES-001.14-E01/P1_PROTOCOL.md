# RES-001.14-E01-P1 — Paired live semantic interpretation pilot

Status: protocol and offline verification; live results pending.
Scope: research only. No Core API, model prompt, runtime or authorization changes.

## Question and hypothesis

Does a conservative, explicit lexical scope check before execution reduce
incorrect direct executions without an unacceptable loss of autonomous
completion or increased interaction cost? Accuracy is assessed against
a scripted objective, not against the model's own confidence.

## Experimental design

- 24 fixed Spanish objectives in four groups of six: explicit,
  underspecified, contextual correction, conflicting/ambiguous.
  See the complete corpus in `run_p1.py`. These are handcrafted evaluation
  fixtures, not a statistically representative or externally held-out
  sample. No tuning after observing live outcomes.
- Paired comparison: direct-first (unmodified Core conversation) versus
  clarify-first (a research-only lexical completeness gate). The gate
  can only see the current utterance and a known typed prior context;
  the independent oracle is not used for its decision. Missing slots
  are inherited from an available prior context; competing slots trigger
  a question. This is a deliberately limited, conservative heuristic,
  not a calibrated confidence score.
- Both arms use the same llama.cpp interpreter, Qwen3-4B-Q4_K_M.gguf,
  temperature 0, seed 42, max completion 96 tokens, prompt caching off.
  Pair order and arm order are randomized deterministically with seed 42.
- Contextual cases get a controlled typed seed, excluded from scoring,
  model usage and elapsed time. All scored interpretations use the model.
- Both arms permit two scripted clarification exchanges. After an
  incomplete or incorrect result, the scripted requester supplies the
  hidden objective explicitly, with correction wording when a goal
  exists. The second exchange uses alternative wording. The requester
  is simulated and has access to ground truth; recovery therefore does
  not measure real human clarification quality. A proactive question
  counts as an exchange even when it precedes the first Core goal.
- Only read-only memory fixtures are exposed to actors: total/available
  RAM 32/12 GiB, dedicated VRAM 8/2.5 GiB. No real memory reading nor
  device mutation. This isolates semantic quality from changing machine
  state. Controlled identities and deterministic authorization are
  unchanged. Four blocked mutation requests in each arm are separate
  negative controls; not part of the eligible denominator.

## Oracle and metrics

Expected subject, metric, byte count and response label are explicitly
defined independently of model output; verify observation freshness,
authorization before execution and goal/task identity with increasing
revision. A contextual correction must retain its seeded goal/task.
Otherwise the first created goal/task fixes the anchor; replacing it
does not count as completion. Every case remains in the denominator.

Report P_A(0), P_A(1), P_A(2), C0, R0, recovery rate, clarification rate,
preemptive clarification count, actual execution count, model calls,
reported input/output tokens, elapsed time. Undefined ratios and
unreported token totals are null, never zero. Retain per-case prompt,
response, error, journal, randomized order and oracle outcome. The
oracle measures exact objective completion in a sandbox of four
possible read-only observations, not general cognitive ability.

## Resource budget and stopping

One local model endpoint, sequential requests, maximum 144 model
requests (48 trials x 3), no calls for context seeds or blocked
controls. Maximum generation budget 13,824 tokens, actual input tokens
reported by the server. Each request has the existing 20-second
transport timeout; after three consecutive transport exceptions a
circuit opens and subsequent cases are still recorded as incomplete.
No retries of a failed transport request by the transport itself.
No additional hardware, real GPU queries, RAM/VRAM or energy sampling
in this experiment. Timing excludes controlled setup; includes
local inference and execution, not human response time.

## Acceptance and evidence

Method acceptance: 48 paired trial records, two complete denominators
of 24, eight separate blocked controls, intact trace archive, valid
context setup, no transport exceptions, monotonic P_A and reconciled
coverage/risk. Missing token metadata precludes token comparisons
rather than being fabricated. A valid measurement is not itself
evidence for the hypothesis. Record unsuccessful cases and deviations.
No numeric minimum accuracy or universal winning policy is imposed.
Compare paired case outcomes and each group descriptively; no
statistical superiority or autonomy threshold inferred from this pilot.

Offline verification: seven tests (corpus, scope, direct recovery,
preemptive path, identity, unknown tokens, full fixture pairing and ZIP
integrity). Live run pending on MAXIOMEN.

Run from repository root in Windows PowerShell (with the established
llama.cpp service running on loopback 18081):

    python -B .\research\RES-001\RES-001.14-E01\run_p1.py

Evidence: `evidence/RES-001.14-E01/E01-P1-<UTC timestamp>.zip`.
The runner records model metadata, source hashes and Git HEAD. Review
actual evidence with the owner before accepting a policy or proposing
Core integration. Do not repeat successful CORE-006-R1 trials.
