# Automation validation (development environment, 2026-12-20)

The runner and unit tests were compiled with Python and eight synthetic self-tests passed. They test the case matrix (18 unique cases, alternating control/treatment order for each thread count across rounds), benchmark row validation, effective spin-count verification, rejecting non-CPU rows and invalid/multiple records, correct treatment of censored timeouts and incomplete evidence, plus subprocess success and timeout handling with a stub executable.

Commands executed in the document assembly environment:

```bash
python3 -m unittest -v test_runner
python3 -m py_compile run_ab.py test_runner.py
```

Outcome: 8 tests passed. These are mock/automation validation results, **not MAXIOMEN measurements**. Actual pinned llama-bench JSONL schema and behavior must still be verified by the controlled local run; the parser validates required fields and will fail closed if they do not match. No inference, model binary, GPU/CPU benchmarking or actual 18-case experiment was executed in the document assembly environment. No host telemetry or GitHub publication was performed.
