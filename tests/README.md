# Albert Core tests

Run the synthetic CORE-003 through CORE-006 suites from the repository root:

```text
python -B -m unittest discover -s tests -p "test_*.py" -v
```

No inference service, GPU or manual input is required. The separate
foundation check remains `python -B scripts/check_core_foundation.py`.
Experimental regressions remain alongside each experiment.

The optional demonstration is `python -B scripts/demo_actor_runtime.py`.
It automatically exports a complete synthetic journal under
`evidence/CORE-004/`.

The offline conversation demonstration is `python -B scripts/demo_conversation.py`.
It logs exact responses in `evidence/CORE-005/` and requires no live inference.
The optional `--live-model` flag requires an already running loopback service;
observations remain synthetic.

For the native Windows target validation, run `python -B scripts/run_real_memory.py`.
This distinct gate reads actual RAM/VRAM and stores a ZIP in `evidence/CORE-006/`;
unit tests remain offline. Optional live model mode requires an existing local server.

CORE-006-R1 targeted harness regression: `python -B -m unittest discover -s tests -p test_refinement_validation.py -v`.
Live clarification recovery uses `python -B scripts/run_refinement_validation.py` on native Windows with the established local model running.
