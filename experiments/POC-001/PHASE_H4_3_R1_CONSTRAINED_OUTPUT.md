# POC-001-H4.3-R1 — Registry-generated constrained output

## Objective and hypothesis
Use Ollama structured output with a JSON Schema derived from the existing intent
registry rather than its generic JSON mode. The hypothesis is that the generation
constraint reduces malformed classifier records without adding intent-specific
repairs, changing models or increasing the context budget.

## H4.3 target evidence
Owner-provided H43_results.json: Qwen3 8B achieved 50/52 equivalent functional
cases (22/24 classifiers, 12/12 dialogue, 16/16 context); 14B achieved 52/52.
Both completed with zero transport errors. Median classifier times 352 ms and
1766 ms respectively. Both 8B homepage failures contained invalid model output
(one JSON object with an unexpected prompt-fragment key and one malformed JSON
generation reaching 128 tokens). No invalid action was executed. Both models
had 22/24 expected v2 records; the 14B generic-music mismatch was refused
by the existing policy, followed by the appropriate dialogue clarification.

## Reuse and requirements
Ollama documents passing a JSON Schema object in the format field:
https://docs.ollama.com/capabilities/structured-outputs
https://ollama.com/blog/structured-outputs

Use the existing local chat transport; no additional dependency or grammar
engine. Actual support for the generated anyOf branches on MAXIOMEN remains
to be measured. No automatic fallback to generic JSON on transport failure.
Keep previous v1 response compatibility at the existing untrusted-output
boundary; benchmark reports those responses separately from v2 contract validity.

## Design and implementation
IntentResolver.output_schema generates mutually exclusive anyOf branches for
each registered intent and a reserved unrecognized branch. Each branch requires
intent and parameters; the nested parameter object accepts only registered
names and declared types. Required execution slots remain optional in the wire
schema, allowing clarification rather than fabricated values. Parameterless
actions and unrecognized accept an empty object only. String length bounds
come from ParameterSpec; the search limit remains 100 characters. Custom
validators, defaults, missing-slot resolution, literal evidence, independent
authorization and confirmation remain local. Schema-valid structure is never
a permission grant or a guarantee of semantically correct classification.

Only the conversational action classification call requests the generated
schema. Legacy standalone classifier and conversational free text are unchanged.
The classifier prompt, Qwen models, 2048-token context, sampling and 128-token
output budget are unchanged for comparison. The benchmark retains the same
cases and scoring, records the generated schema, per-call schema hash, observed
completion reason and stricter post-generation v2 validity (includes custom
validators). A valid legacy response does not count as v2 contract-valid.
No real agent is executed by the benchmark.

## Acceptance and evidence
Offline: 361/361 unit tests (349 previous, with obsolete JSON-format assertions
updated, plus 12 regressions). Local independent Draft 2020-12 schema validation
and 21 sample checks passed using already-available jsonschema; no new runtime
dependency. New tests cover registry extension, zero/multiple/partial slots,
unknown keys, types, fresh schemas, actual request payload, malformed responses,
transport rejection without downgrade, independent evidence validation and
benchmark measurement.

Target: run python3 -B benchmark_dialogue_models.py --repetitions 2.
Use the same 24 classifier, 12 dialogue and 16 context opportunities per model.
Target equivalent functional 52/52, no transport failures, all constrained calls
return locally valid v2 contracts; report exact expected semantic v2 matches
separately. Compare latency with H4.3 under similar conditions. If the engine
rejects the schema, preserve the error and investigate compatibility instead of
silently falling back. A zero-error synthetic run is not universal reliability.

## Resources and limitations
No new dependency, model or context size; schema generation and payload overhead
are not yet measured on MAXIOMEN. Tests here do not exercise native Ollama grammar
compilation or live inference. Voice integration and actual agent action retests
remain pending. RES-002.12 is registered separately as pending research;
this change does not implement the Human–Albert Interaction Protocol.
No change to EXP-002 outcome or research priorities.
