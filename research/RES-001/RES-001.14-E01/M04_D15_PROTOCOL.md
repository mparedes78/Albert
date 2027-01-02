# RES-001.14-E01-M04-D15 | Task decomposition across domains

Hypothesis: without prompt tuning, R4 can identify necessary requester input and preserve independently ready tasks across new domains. This is a development set with provisional analyst references pending owner review. Frozen inputs, R4 MD, schema, engine configuration and sampling remain unchanged during the run. No Core modifications or task execution.

15 independent initial requests per model. Four scripted follow-ups (04, 05, 06, 15) are supplied after a parsed initial response regardless of whether the model elicited them. Report both strata separately. The final response to 15 should preserve the area prerequisite. In 08 publication approval is deferred until the draft exists. In 09 the missing capability is not a question for the requester. Preserve equivalent decompositions for human review.

Budget per model: at most 19 calls, 640 output tokens each, context 2048. Stop that trial on overflow or invalid JSON. No silent truncation or automatic retry. Target full coverage of necessary inputs, tasks, dependencies and approvals, zero invented facts and unnecessary blocking questions. Record structural validity, requester flag agreement and task shape separately over all planned turns. Task shape compares ready states, prerequisite counts and blocker kinds without relying on local IDs. It can miss wrong references or penalize a valid alternate graph. ID set equality does not prove semantic stability. Review variables, goals, scope, question quality and task semantics independently. These are decomposition diagnostics, not objective completion or Precision at A.

Use Windows PowerShell 5.1 at C:\AlbertIQ with Git, Python 3.14, existing R4 setup and archives. The root delivery script contains private references. Never commit the root copy or evidence. Preparation writes M04_D15_Golden.json to private local evidence and installs only the runner, requests and protocol in research. The runner only sends request, context, frozen system MD and same-trial dialogue. Preserve original golden judgments and record later corrections separately.

    python -B .\AlbertIQ_M04_D15.py --prepare

After committing the three files, free GPU memory and select performance mode. The verified R2 launcher manages Ubuntu-24.04 WSL2 and llama.cpp b13368 sequentially, reusing a matching service and closing only owned services. Do not launch Ollama. If a pre-existing model remains loaded, its owner must stop it before switching models.

    python -B .\research\RES-001\RES-001.14-E01\AlbertIQ_M04_D15.py --live both

Use --live 4B or --live 14B for a pending arm only. Inspect E01-M04-D15-* in evidence/RES-001.14-E01. Retain offline receipt, server logs and both sealed ZIPs with summary and diagnostics. No automatic publication.
