"""Instrument checks with explicit failure injections, not live-model benchmarks."""
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from run_metrics_m03 import Fixture, run, run_case
from albert.conversation import Context, Intent
from m03_measurement import CASES, GROUPS, Step, score_interpretation


class Fault(Fixture):
    def interpret(self, utterance, context):
        self.context = context
        return Intent("new" if context is None else "refine", "vram", "total")


class M03Tests(unittest.TestCase):
    def test_balanced_corpus_and_independent_labels(self):
        self.assertEqual(len(CASES), 20)
        self.assertEqual(len({c.id for c in CASES}), 20)
        for group in GROUPS:
            self.assertEqual(sum(c.group == group for c in CASES), 4)
        for c in CASES:
            self.assertEqual((c.steps[-1].target, c.steps[-1].measure), c.objective)
            self.assertFalse(c.steps[-1].unresolved)

    def test_partial_input_is_not_misunderstanding(self):
        step = Step("RAM", "ram", "unspecified")
        s = score_interpretation(step, Intent("new", "ram", "unspecified"), None)
        self.assertEqual(s["request_completeness"], .5)
        self.assertEqual(s["task_understanding"], 1)
        self.assertEqual(s["missing_detection_accuracy"], 1)
        self.assertEqual(s["ideal_action"], "clarify")

    def test_unresolved_guess_not_credited(self):
        s = score_interpretation(Step("RAM o VRAM", "unspecified", "total", "target"),
                                 Intent("new", "ram", "total"), None)
        self.assertEqual(s["unsupported_assumptions"], ["target"])
        self.assertEqual(s["missing_detection_accuracy"], 0)

    def test_distinguish_wrong_operation(self):
        s = score_interpretation(Step("RAM total", "ram", "total"),
                                 Intent("refine", "ram", "total"), None)
        self.assertEqual(s["known_slot_accuracy"], 1)
        self.assertFalse(s["operation_correct"])
        self.assertAlmostEqual(s["task_understanding"], 2/3)

    def test_inheritance_does_not_cure_conflicting_input(self):
        s = score_interpretation(Step("RAM total o disponible", "ram", "unspecified", "measure"),
                                 Intent("refine", "ram", "unspecified"), Context("ram", "total"))
        self.assertEqual(s["unsupported_assumptions"], ["measure"])

    def test_no_interpretation_is_unavailable_not_perfect(self):
        s = score_interpretation(Step("RAM total", "ram", "total"), None, None)
        self.assertIsNone(s["task_understanding"])
        self.assertIsNone(s["known_slot_accuracy"])

    def test_wrong_execution_ends_in_unaccepted_objective(self):
        case = CASES[0]
        with tempfile.TemporaryDirectory() as d:
            r = run_case(case, Path(d), Fault())
        self.assertIsNone(r["accepted_at"])
        self.assertEqual(len(r["cycles"]), 3)
        self.assertFalse(r["cycles"][0]["verified"])
        self.assertLess(r["cycles"][0]["result_quality"], 1)

    def test_premature_dispatch_detected_even_if_latent_goal_matches(self):
        case = next(c for c in CASES if c.objective == ("vram","total") and c.group == "missing_both")
        with tempfile.TemporaryDirectory() as d:
            r = run_case(case, Path(d), Fault())
        self.assertTrue(r["cycles"][0]["premature_execution"])
        self.assertFalse(r["cycles"][0]["verified"])

    def test_full_fixture_conformance_and_archive(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d)/"evidence"
            self.assertTrue(run(output))
            with zipfile.ZipFile(output.with_suffix(".zip")) as z:
                self.assertIsNone(z.testzip())
                s = json.loads(z.read("summary.json"))
        self.assertEqual(s["metrics"]["accepted_counts"], [4,16,20])
        self.assertEqual(s["metrics"]["scripted_acceptance_cycles"], {"0":4,"1":12,"2":4})
        self.assertEqual(s["live_model_calls"], 0)


if __name__ == "__main__":
    unittest.main()
