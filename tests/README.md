# Albert Core tests

Run the synthetic CORE-003 contract suite from the repository root:

```text
python -B -m unittest discover -s tests -p test_actor_interaction.py -v
```

No inference service, GPU or manual input is required. The separate
foundation check remains `python -B scripts/check_core_foundation.py`.
Experimental regressions remain alongside each experiment.
