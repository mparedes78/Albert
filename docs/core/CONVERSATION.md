# CORE-005 — Conversational Integration v1

Date: 2026-12-31. Prerequisite: CORE-004 integrated into develop.
Branch: `feature/CORE-005-conversation`.

## Objective and hypothesis

A user can express a bounded memory question, receive a verified answer,
and refine the request while retaining goal identity. A replaceable
interpreter proposes typed intent; it never executes work, grants
authorization or produces the factual result. The first scope remains
the four memory metrics from CORE-003. Reuse the actor runtime rather
than calling hardware or inference directly from the conversation layer.

## Implementation plan

- Extract the strict JSON decoding / local chat completion approach
  from INTENT-E2E-007-J; preserve that experiment unchanged.
- Define a tiny intent contract: new query, refinement, or unsupported;
  target (RAM/VRAM/unspecified) and measure (total/available/unspecified).
- Maintain session-local typed context, not a transcript or model memory.
  An explicit refinement inherits omitted slots and retains the goal/task
  IDs; a new query gets new IDs. After dispatch, use the returned last
  revision plus one for any correction, including reassignment.
- Ask only for missing target or measure. Do not send an incomplete
  task to an executor. A conventional initial "how much memory" query
  means total visible RAM; the interpreter must express this explicitly.
- Map intent slots deterministically to configured subject IDs and
  existing metrics. This slice supports one configured RAM subject and
  at most one configured GPU subject; do not infer device identity.
- Reuse runtime dispatch, independent policy and validated observations.
  Render the returned value and exact metric label using deterministic
  byte-to-GiB conversion; never ask the model to rewrite numeric facts.
- Add a loopback llama.cpp chat adapter (port 18081, bounded timeout /
  response, strict enum schema) and an injected interpreter for offline
  tests. The adapter is provisional; no model is started by default.
- Record exact displayed responses, typed intents, correlating IDs and
  dispatch traces in a local JSON journal. Raw user input is not retained
  by the conversation journal. All observations in the demo are fixtures.

An unsupported input clears conversational context. Interpreter failures
also clear context; there is no guessed fallback. A simple Spanish
mutation/negation guard rejects known hazardous or compound phrases
before interpretation; it is defense in depth, not a full natural language
security policy. Only the read-only capability can be constructed, and
the CORE-003 policy remains authoritative. No arbitrary actions, shell,
window control, consent flow, real platform data, voice, or remote nodes
are added. Do not equate a typed result with proof of comprehension.

## Acceptance cases (predeclared)

| ID | Expected behavior |
|---|---|
| CORE-005-T01 | Memory question dispatches through actors and renders the exact verified metric and value. |
| CORE-005-T02 | Correction from total RAM to available VRAM keeps goal/task IDs, advances revision after reassignment and queries only the new metric. |
| CORE-005-T03 | Missing target/measure asks clarification without executing; refinement completes the same task. |
| CORE-005-T04 | Unsupported/mutation/negation input produces no execution; stale context is not silently reused. |
| CORE-005-T05 | Malformed, extra, duplicate, unknown or wrong-type intent fields fail closed; interpreter failure cannot trigger work. |
| CORE-005-T06 | Runtime denial, unavailable or failure returns honest status without numeric claims. |
| CORE-005-T07 | Only configured subjects and four exact metrics are reachable; extractor cannot grant permission or construct arbitrary task parameters. |
| CORE-005-T08 | Local JSON journal retains exact responses and dispatches without raw transcript; prior evidence is not overwritten. |
| CORE-005-T09 | Loopback adapter requests bounded strict JSON output; malformed/truncated responses fail closed. Mock transport tests only. |
| CORE-005-T10 | CORE-003/004 remain passing; offline test/demo do not start LLM, access hardware or network. |

## Resource constraints

Python standard library only. One interpreter call per eligible text
turn, bounded user input and bounded output, one synchronous dispatch.
No model selection, training, context cache, persistent memory,
production language or latency threshold is established. Live model
classification quality and physical measurement correctness remain
separate validation gates.

## Evidence and conclusion

Development-copy verification: **67/67 passing** (21 new conversation /
adapter tests and 46 prior Core regression tests). The offline demo
returned the following exact responses:

- `RAM total visible: 32.00 GiB.`
- `VRAM dedicada disponible: 2.50 GiB.`
- `No ejecuté ninguna acción.`

Both reads retained a shared goal/task identity and used different
proposal revisions; the actor runtime reassigned after an explicit
decline, and the mutation request generated no dispatch. The journal
contains the exact response, intent, interpreter type and full dispatch
records; the displayed readings are synthetic, not MAXIOMEN measurements.

Reproduction (from the repository root):

```text
python -B -m unittest discover -s tests -p "test_*.py" -v
python -B scripts/demo_conversation.py
```

The demonstration automatically creates a new JSON file under ignored
`evidence/CORE-005/`. No manual input is necessary. If the 007-J local
llama.cpp service is already running, an optional separate validation
is `python -B scripts/demo_conversation.py --live-model`. This still
uses synthetic readings and must not be treated as real hardware evidence.
It reports PASS or DEVIATION based on the expected responses and
correlation. The live model path was not executed in the development
environment; mocked HTTP tests only establish the adapter contract.

The logical hypothesis is supported by scripted intent execution and
mocked adapter tests. Real Spanish interpretation quality, real platform
observations, runtime performance and branch integration remain pending.
