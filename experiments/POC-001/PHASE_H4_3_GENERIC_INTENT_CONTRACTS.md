# POC-001-H4.3 — Generic intent contract engine

## Objective and hypothesis
An extensible intent registry should describe zero, one or many typed
parameters and drive structural validation and clarification without editing
the resolver. The hypothesis is that a v2 model record with a parameter
object reduces the ambiguous empty-query artifacts of the legacy contract.

## H4.2 target evidence
Owner-supplied H42_results.json: both models completed 24 classifier, 12
baseline dialogue and 16 context turns. 8B: authorized strict 21/24,
equivalent 23/24; 14B: strict 22/24, equivalent 24/24. Both passed all 28
dialogue/context turns; no transport errors. Median classifier 310 vs
1574 ms; reported resident model size 5.3 vs 9.8 GB. 8B was 100% GPU;
14B 37% CPU / 63% GPU. 8B emitted null legacy query for one homepage
request; both omitted one article from a test title in both repetitions.
These are target benchmark results, not formal EXP-002 acceptance.

## Requirements and constraints
- Version 2 model record: {intent, parameters}; a direct action uses {}.
- Parameter specifications support string, integer and boolean values,
  required/optional fields, explicit defaults, validation and registered
  literal-answer parsers. Unknown keys, wrong types, malformed records
  and unsupported intents fail closed. Missing is distinct from invalid.
- Resolve missing required parameters in declaration order; retain supplied
  values and defaults. Return immutable state; never grant permission or
  execute an agent from structural validation.
- Keep the existing bounded conversation, independent evidence check,
  authorization, preview, confirmation, cancellation and expiry behavior.
- No new production agent, service, dependency or external endpoint.

## Architecture and implementation
IntentContract and ParameterSpec declare the registry; IntentResolver
validates and returns a Resolution (intent, values, missing, question).
Its fill_next method uses the missing parameter's registered parser;
it does not know any concrete intent. Production dialogue retains this
resolution between turns and calls a registered literal parser to complete
the current slot. The existing media answer parser is injected as a policy.
Classifier prompts list available contracts and request v2 records. The
legacy adapter translates v1 query records, retaining narrow historical
descriptor/homepage-search compatibility. An absent legacy query (null)
is accepted generically for parameterless registered intents only when
independent evidence authorizes the exact candidate. The v2 format
requires an object, not null. A complete structural resolution is projected
to the existing query-only preview/dispatch API and still passes check_plan.

The resolver is exercised with a registered synthetic two-required-slot
intent, boolean default and optional field without modifying resolver code.
The fixture is not registered as a production agent. Existing production
enum, evidence policy and dispatch are intentionally retained; onboarding a
real multi-parameter agent requires a separate generic dispatch/authorization
adapter change. This phase proves generic parameter resolution, not universal
agent registration or end-to-end multi-parameter execution.

## Acceptance and evidence
Offline: run python3 -B -m unittest -q. All 335 baseline tests plus 14 new
tests must pass, covering extension without resolver changes, zero/multiple
parameters, type and default constraints, unknown keys, immutable state,
missing-slot continuation, legacy parameterless normalization, v2 direct
and contextual requests, authorization and benchmark compatibility.

Target: close other Albert sessions and run
python3 -B benchmark_dialogue_models.py --repetitions 2.
Same 52 opportunities per model as H4.2; report strict and equivalent
authorized scores, dialogue/context steps, latency and transport failures.
New v2 wire score explicitly expects missing media query as a partial
record rather than unrecognized. Historical raw scoring projects only
complete v2 records to the old shape; partial v2 results do not count
as raw legacy matches. Compare authorized functional and dialogue
results directly, not raw wire scores without this qualification.
Acceptance target: 52/52 equivalent functional results and no transport
failure for both models, with a separate v2 wire score. The benchmark
does not execute agents. Check spoken dialogue separately.

## Resource budget and limitations
No new model, dependency or context window. Default Qwen3 8B, 2048-token
configuration unchanged. No live timing, memory or voice claims until
MAXIOMEN retest. No persistent memory or newly supported media playback.
Natural language interpretation and domain-specific independent policy
remain imperfect; the legacy compatibility code is not generic inference.

Offline result: 349/349 tests passed (335 baseline + 14 new).
Target H4.3 retest: NOT RUN. EXP-002 formal outcome unchanged.
