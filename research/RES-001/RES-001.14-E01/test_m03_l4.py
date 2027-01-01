"""Test the L4 instrument only; no live server is contacted."""
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from m03_measurement import CASES as DEVELOPMENT, GROUPS, summarize
from m03_l4_corpus import CASES
from run_metrics_m03 import run_case
from run_m03_l4 import run, qualify
from run_m03_l3 import PROMPT
from run_m03_l2 import PromptTransport


class QualificationTests(unittest.TestCase):
    def test_new_balanced_corpus(self):
        self.assertEqual(len(CASES), 20)
        self.assertEqual(len({c.id for c in CASES}), 20)
        for group in GROUPS:
            self.assertEqual(sum(c.group == group for c in CASES), 4)
        for goal in {c.objective for c in CASES}:
            self.assertEqual(sum(c.objective == goal for c in CASES), 5)
        self.assertFalse({c.steps[0].utterance for c in CASES} &
                         {c.steps[0].utterance for c in DEVELOPMENT})

    def test_reference_corpus(self):
        with tempfile.TemporaryDirectory() as tmp:
            records = [run_case(c, Path(tmp)) for c in CASES]
        m = summarize(records)
        self.assertEqual(m["accepted_counts"], [4,16,20])
        for step in m["step_metrics"]:
            self.assertEqual(step["premature_executions"], 0)
            for f in ("operation", "known_slots", "unresolved_slots", "actions"):
                self.assertEqual(step[f]["incorrect"], 0)

    def test_frozen_prompt_and_live_accounting_with_scripted_transport(self):
        lookup = {step.utterance: step for c in CASES for step in c.steps}
        prompt = PROMPT.read_text(encoding="utf-8").strip()
        def fake(payload, port):
            self.assertEqual(payload["messages"][0]["content"], prompt)
            raw = json.loads(payload["messages"][1]["content"])
            self.assertEqual(set(raw), {"context", "utterance"})
            step = lookup[raw["utterance"]]
            return {"choices": [{"finish_reason":"stop", "message":{"content":json.dumps(
                {"operation":"refine" if raw["context"] else "new",
                 "target":step.target,"measure":step.measure})}}],
                "usage":{"prompt_tokens":300,"completion_tokens":20}}
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)/"control"
            result = run(output, 18081, PromptTransport(prompt, fake), {}, {})
            with zipfile.ZipFile(output.with_suffix(".zip")) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(len(json.loads(z.read("summary.json"))["corpus"]),20)
        self.assertEqual(result["metrics"]["accepted_counts"],[4,16,20])
        self.assertEqual(result["transport_attempts"],40)
        self.assertEqual(result["qualification"]["outcome"],"PASS")

    def test_transport_failure_and_missing_usage(self):
        def fail(*args):
            raise OSError("test")
        with tempfile.TemporaryDirectory() as tmp:
            result = run(Path(tmp)/"fail",18081,fail,{}, {})
        self.assertFalse(result["measurement_valid"])
        self.assertEqual(result["qualification"]["outcome"],"INVALID")
        self.assertEqual(result["metrics"]["accepted_counts"],[0,0,0])
        self.assertEqual(result["transport_attempts"],3)
        self.assertFalse(result["qualification"]["checks"]["at_most_1000_tokens_per_verified_objective"])
        self.assertEqual(qualify(dict(result, measurement_valid=True))["outcome"],"DEVIATION")


if __name__ == "__main__":
    unittest.main()
