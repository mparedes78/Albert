# POC-001-H4.1 — Local model comparison (EXP-003 precursor)

## Objective and hypothesis

Compare Qwen3 8B and Qwen3 14B with the same previously observed Spanish requests and the same H3.4-R1 dialogue contract. Hypothesis: a larger model may improve structured interpretation, but a dialogue-state defect can persist across models. This is a diagnostic, not formal EXP-003 acceptance or a model selection decision.

## Method

Two tracks use fixed synthetic text only:

- Classifier: 12 user-evidence chains, including dollar quotation, hardware capacity, YouTube home/search, Queen, Ramones, rock, generic music, multi-turn clarification and negation.
- Dialogue: three isolated scenarios (six turns per repetition), including contextual music, dollar quote and a topic switch from dollar to music. Compare expected turn kind and exact intended preview; no affirmative confirmation is submitted. A sentinel executor raises if invoked.

Both models use the exact current model prompt, options, schema handling, local loopback transport and deterministic authorization. The model name alone changes. Model text is captured in bounded form for diagnosis. Scores distinguish original classifier intent/query matches from authorized plan matches and full dialogue turn matches. Case/accent normalization applies to query text; alternate sensible wording can score a mismatch and should be reviewed manually. A non-action adapter result counts only when the response completed without error. Conversational fluency, ASR accuracy and actual agent execution are not measured.

## Resource and privacy constraints

Use the two existing installed models only, no pulls or external services. Quit Albert and other Ollama jobs before the test. The harness lists installed and resident models; it refuses to start if another model is resident. It unloads the two tested models if resident, then loads one model at a time and unloads it between blocks without stopping the Ollama server. This is an explicit benchmark lifecycle decision. A repeated transport failure or elapsed block budget (checked between cases/scenarios) stops that block; incomplete results remain labelled and are not compared as complete. Existing local request timeout remains 45 seconds plus the bounded transport wrapper. The 14B model may require CPU offload on an 8 GiB GPU; no speed or feasibility claim is made before measurement.

Record wall time, Ollama response duration/load/eval metrics where available, and an Ollama ps residency snapshot before unloading each model. This is not a full host/guest RAM or peak VRAM measurement. No microphone, speech synthesis, account access or real agent invocation. The report contains only fixed test requests and generated responses and is written locally under ~/AlbertIQ/evidence/POC-001/model-comparison. The benchmark does not publish it.

## Execution and acceptance

From WSL2 with native Windows Ollama running:

```bash
python3 -B -m unittest -q
python3 -B benchmark_dialogue_models.py --repetitions 2
```

Default two repetitions produce 24 classifier attempts and 12 dialogue turns per model, subject to stopped-block handling. One repetition is the shorter smoke run. Each completed model must have all expected cases, no agent execution, and a persisted report. Compare raw accuracy, authorized plans, dialogue success and median classifier latency with denominators. Review ambiguous matches and incomplete runs before choosing a model.

## Evidence and limitations

324/324 offline tests passed (12 new benchmark tests). No actual Qwen model comparison was run in the development environment. MAXIOMEN execution pending. No code change to the conversational core, listening, authorization or agent behavior, and no EXP-002 formal outcome change.
