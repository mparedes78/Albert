"""Metric-accounting verification for the stipulated fixture."""
import unittest
from pilot import SCENARIOS, THRESHOLDS, evaluate


class PilotTests(unittest.TestCase):
    def test_all_policies_reconcile(self):
        for tau in THRESHOLDS:
            p = evaluate(tau)
            self.assertEqual(p["n"], 12)
            self.assertLessEqual(p["p_a0"], p["p_a1"])
            self.assertLessEqual(p["p_a1"], 1)
            self.assertEqual(p["direct_success"] + p["direct_wrong"], p["direct_attempts"])
            self.assertEqual(p["questions"], 12 - p["direct_success"])
            self.assertTrue(all(not row["direct"] for row, case in zip(p["rows"], SCENARIOS)
                                if not case.required_complete))
            if p["direct_coverage"]:
                self.assertAlmostEqual(p["p_a0"], p["direct_coverage"] * (1 - p["direct_risk"]))

    def test_no_direct_execution_undefined_risk_and_recovery(self):
        p = evaluate(1)
        self.assertEqual(p["direct_attempts"], 0)
        self.assertIsNone(p["direct_risk"])
        self.assertIsNone(p["recovery_rate"])

    def test_expected_endpoint_counts(self):
        direct = evaluate(0)
        self.assertEqual((direct["direct_success"], direct["direct_wrong"],
                          direct["final_success"]), (6, 4, 10))
        ask = evaluate(1)
        self.assertEqual((ask["questions"], ask["final_success"]), (12, 9))

    def test_invalid_threshold_and_empty_corpus(self):
        for t, cases in ((-1, SCENARIOS), (1.1, SCENARIOS), (.5, ())):
            with self.assertRaises(ValueError):
                evaluate(t, cases)


if __name__ == "__main__":
    unittest.main()
