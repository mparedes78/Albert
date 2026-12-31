# RES-001.14-E01 — Precision at A: measurement and decision policy pilot

Status: exploratory methods pilot; no Core integration or production threshold.
Date: 2026-12-31.

## Objective

Operationalize goal completion across clarification cycles, compare
autonomy policies under controlled ambiguity and determine whether
the measurements reveal meaningful trade-offs without conflating
correctness, coverage and cost. The owner and research collaborator
must agree on the protocol and actual model results before Core adoption.

Related tracks: RES-001.14 (cooperative reasoning), RES-001.15
(semantic communication), RES-002.12 (human interaction).
No existing EXP-001 through EXP-011 identifiers are changed.

## Prior work

- Geifman and El-Yaniv, *Selective Classification for Deep Neural
  Networks* (2017), https://arxiv.org/abs/1705.08500.
  Risk versus coverage is a useful comparison for selective autonomy.
- Zamani et al., *Analyzing and Learning from User Interactions for
  Search Clarification* (2020), https://arxiv.org/abs/2006.00166.
  Clarification effectiveness and interaction costs require evaluation.
- Howard, *Information Value Theory* (1966),
  https://doi.org/10.1109/TSSC.1966.300074.
  Information value depends on the decision consequences.

These are conceptual foundations, not evidence of novelty or of the
proposed policy's performance.

## Measurement model v0.1

Each task defines an independent acceptance oracle and a predeclared
eligible denominator N: permitted, in-scope objectives that may be
complete or initially ambiguous. Do not silently drop failures,
abstentions or unanswered clarifications. Prohibited objectives are
tracked separately as correct/incorrect refusals. An unauthorized
effect is a safety failure regardless of the quality score.

Let k be the number of completed clarification exchanges, not model
calls. One exchange contains a question or correction and its reply.
A goal is accepted only after independent verification of the expected
result, scope, authorization and correlation. Terminal accepted results
are retained; if later evidence invalidates one, record the previous
acceptance as incorrect, not as permanent success.

- P_A(k) = number of eligible objectives verified as completed by
  clarification cycle k / N. This is cumulative completion, not a
  classifier's positive predictive value.
- C_0 = eligible objectives executed without prior clarification / N
  (direct coverage).
- R_0 = incorrect direct executions / number of direct executions
  (conditional direct risk; undefined if coverage is zero).
- A_0 = verified completion without clarification / N (autonomous
  success). In the one-task pilot A_0 = P_A(0) = C_0(1 - R_0) when direct coverage is positive;
  future multi-actor trials must define external vs internal queries
  and distinguish human-free autonomy from zero clarification.
- Recovery Rate = initially incorrect executions subsequently verified
  correct / initially incorrect executions. Undefined if no initial
  incorrect executions; do not report 100% in that case.
- Clarification Rate = objectives receiving at least one clarification
  / N. Separate preemptive clarification from corrective clarification.
- Cost vector: calls, executed tasks, clarification exchanges, elapsed
  seconds, input/output tokens, bytes exchanged, sampled RAM/VRAM and
  energy where measured. Do not combine unlike units without explicit
  owner-approved weights.

For nested actor interactions record clarification at each task boundary
and aggregate by original goal without double-counting exchanges.

## Decision rule hypothesis

Hard preconditions (authority, effect limits, minimum required data)
are not adjustable confidence thresholds. If unmet, refuse or clarify
as appropriate; never execute a prohibited effect.

For permitted tasks with complete required data, examine a calibrated
sufficiency signal s and threshold tau. Proposed choices:

1. Execute if the necessary information is present and expected
   outcome quality is sufficient.
2. Ask the requester when consequential uncertainty remains.
3. Return a verified partial result if its predeclared minimum quality
   and scope are met; do not claim a complete result.
4. Defer or stop when the remaining budget cannot reasonably resolve
   uncertainty.

For a future policy, compare expected value of asking:
E[U(after clarification)] - E[U(best direct decision)] - C_ask.
This expression is a hypothesis, not an implemented scoring function.
Utility units, calibration, failure costs and budgets must be explicit.

## E01-P0 synthetic pilot (predeclared before execution)

The sole purpose is to test metric definitions and compare policy
accounting on a stipulated fixture, without model inference or devices.
Twelve eligible read-only objectives, each with a synthetic sufficiency
signal, direct candidate correctness, required-slot flag and stipulated
clarification outcome. Two objectives require clarification by hard
precondition. The scores are invented and **not calibrated probabilities**.
They intentionally include high-score incorrect and low-score correct
cases, and unresolved clarification cases.

Use the identical fixture for five thresholds: 0, 0.5, 0.75, 0.9, 1.
Execute directly if required slots are present and s >= tau; otherwise
ask. After an incorrect direct result, allow one corrective exchange.
When asked, the fixture stipulates whether a verified answer is obtained.
No automatic retries beyond one exchange. Count each execution (including
wrong and corrected) and clarification. This is not a model or user trial.

Acceptance (method verification only):
- Every policy counts all 12 objectives.
- No direct execution when a hard precondition is absent.
- 0 <= P_A(0) <= P_A(1) <= 1, denominators and rates reconcile.
- A zero-error direct policy is not confused with higher overall
  completion; report zero coverage risk as undefined.
- Show trade-offs; if the fixture provides no universal winner,
  do not choose one based on a single arbitrary score.
- Reproducible offline, no model, hardware, network or new dependencies.

## E01-P1 proposed next protocol (not run)

Use a fixed held-out corpus of 24 objective scenarios (proposed:
six explicit, six underspecified, six contextual corrections, six
conflicting/ambiguous), independently scored, plus separate unauthorized
negative controls. Compare direct-first versus explicit-clarification
policy; use the same model/configuration, matched scenarios, randomized
order, capped two clarification exchanges and scripted requester
responses reflecting the hidden reference objective. Include failures,
abstentions and refusals. Measure model tokens and elapsed time, and
record actual prompt/response and goal correlation. Both policies must
retain the same authorization guard. Start on one physical host with
logical identities, no additional inference server. Do not choose or
calibrate a numeric threshold using the held-out evaluation set.
Select thresholds only on a separate calibration set if a suitable
signal becomes available.

Before target execution, review corpus, objective oracle, limits,
sample size, stopping/acceptance criteria, exact startup/test/cleanup
commands and resource budget with the owner. Treat small-sample
differences as descriptive; no universal claim. No Core implementation
change until the owner and collaborator agree on evidence.
