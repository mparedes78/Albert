"""Offline validation of CORE-006-R1 scoring and evidence only."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from albert.conversation import Context, Intent
from albert.system_memory import WindowsMemoryProvider, NvidiaMemoryProvider
from run_refinement_validation import CASES, validate

GPU = "GPU-12345678-abcd-1234-5678-123456789abc"


class Delegate:
    def __init__(self, answers):
        self.answers = iter(answers)
        self.calls = []

    def interpret(self, utterance, context):
        self.calls.append((utterance, context))
        return next(self.answers)


class RefinementValidationTests(unittest.TestCase):
    def execute(self, delegate, ram=None):
        ram = ram or WindowsMemoryProvider(lambda: (32 * 2**30, 12 * 2**30))
        gpu = NvidiaMemoryProvider(GPU, lambda args: f"{GPU},8192,2560")
        with tempfile.TemporaryDirectory() as temp, redirect_stdout(io.StringIO()):
            output = Path(temp) / "run"
            outcome = validate(output, ram, gpu, delegate, "fixture")
            with zipfile.ZipFile(output.with_suffix(".zip")) as z:
                self.assertIsNone(z.testzip())
                self.assertEqual(set(z.namelist()), {"summary.json", "R1-T01.json",
                                                     "R1-T02.json", "R1-T03.json"})
                summary = json.loads(z.read("summary.json"))
                journals = [json.loads(z.read(f"{case.id}.json")) for case in CASES]
            return outcome, summary, journals

    def test_all_recovered_at_first_clarification(self):
        delegate = Delegate([Intent("refine", *case.expected) for case in CASES])
        outcome, summary, journals = self.execute(delegate)
        self.assertTrue(outcome)
        self.assertEqual(summary["recovered_first_clarification"], 3)
        self.assertEqual(summary["recovered_within_two_clarifications"], 3)
        self.assertEqual(summary["measurement_mode"], "fixture")
        self.assertEqual(len(delegate.calls), 3)
        self.assertEqual(delegate.calls[0][1], Context("vram", "available"))
        self.assertEqual(summary["historical_initial_interpretation"]["passed"], 3)
        self.assertEqual(journals[0]["turns"][0]["intent"]["target"], "vram")
        self.assertEqual(journals[0]["turns"][1]["response"], "RAM disponible: 12.00 GiB.")
        self.assertEqual(journals[0]["turns"][0]["goal_id"], journals[0]["turns"][1]["goal_id"])

    def test_second_clarification_is_separately_scored(self):
        delegate = Delegate([Intent("refine", "vram", "available"),
                             Intent("refine", *CASES[0].expected),
                             Intent("refine", *CASES[1].expected),
                             Intent("refine", *CASES[2].expected)])
        outcome, summary, _ = self.execute(delegate)
        self.assertTrue(outcome)
        self.assertEqual(summary["recovered_first_clarification"], 2)
        self.assertEqual(summary["recovered_within_two_clarifications"], 3)
        self.assertEqual(summary["cases"][0]["recovered_at"], 2)
        self.assertEqual(len(delegate.calls), 4)

    def test_correct_metric_new_goal_not_full_recovery(self):
        delegate = Delegate([Intent("new", *CASES[0].expected),
                             Intent("refine", *CASES[0].expected),
                             Intent("refine", *CASES[1].expected),
                             Intent("refine", *CASES[2].expected)])
        outcome, summary, _ = self.execute(delegate)
        self.assertFalse(outcome)
        self.assertEqual(summary["recovered_within_two_clarifications"], 2)
        self.assertTrue(summary["cases"][0]["clarifications"][0]["metric_ok"])
        self.assertFalse(summary["cases"][0]["clarifications"][0]["correlation_ok"])
        self.assertEqual(summary["cases"][0]["outcome"], "DEVIATION")

    def test_unrecoverable_case_stops_at_two(self):
        delegate = Delegate([Intent("refine", "vram", "available"),
                             Intent("refine", "vram", "available"),
                             Intent("refine", *CASES[1].expected),
                             Intent("refine", *CASES[2].expected)])
        outcome, summary, _ = self.execute(delegate)
        self.assertFalse(outcome)
        self.assertEqual(len(summary["cases"][0]["clarifications"]), 2)
        self.assertIsNone(summary["cases"][0]["recovered_at"])

    def test_failed_setup_is_not_scored_as_model_failure(self):
        def fail():
            raise RuntimeError("fixture")
        delegate = Delegate([Intent("refine", *CASES[0].expected),
                             Intent("refine", *CASES[0].expected)])
        outcome, summary, _ = self.execute(delegate, WindowsMemoryProvider(fail))
        self.assertFalse(outcome)
        self.assertEqual(summary["valid_setups"], 1)
        self.assertEqual([r["outcome"] for r in summary["cases"]],
                         ["DEVIATION", "SETUP_FAILED", "SETUP_FAILED"])
        self.assertEqual(len(delegate.calls), 2)


if __name__ == "__main__":
    unittest.main()
