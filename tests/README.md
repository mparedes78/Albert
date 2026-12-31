# Albert Core tests

Run the synthetic CORE-003 and CORE-004 suites from the repository root:

```text
python -B -m unittest discover -s tests -p "test_actor*.py" -v
```

No inference service, GPU or manual input is required. The separate
foundation check remains `python -B scripts/check_core_foundation.py`.
Experimental regressions remain alongside each experiment.

The optional demonstration is `python -B scripts/demo_actor_runtime.py`.
It automatically exports a complete synthetic journal under
`evidence/CORE-004/`.
