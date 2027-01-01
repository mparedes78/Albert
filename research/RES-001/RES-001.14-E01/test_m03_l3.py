"""Tests for the new token accounting and prompt integrity, no live model."""
import unittest
from run_m03_l3 import cost_summary, PROMPT, PRIOR_PROMPT


def sample(n=18, i=15739, o=839):
    return {"metrics":{"accepted_counts":[4,14,n],"costs":{
        "prompt_tokens":{"total":i},"completion_tokens":{"total":o},
        "model_calls":{"total":42},
        "elapsed_ms":{"total":18460.465,"per_verified_objective":18460.465/n if n else None}}}}


class L3Tests(unittest.TestCase):
    def test_both_token_directions_included(self):
        c=cost_summary(sample())
        self.assertEqual(c["total_tokens"],16578)
        self.assertEqual(c["tokens_per_verified_objective"],921)
        self.assertEqual(c["input_tokens"],15739)

    def test_unknown_not_zero(self):
        c=cost_summary(sample(o=None))
        self.assertIsNone(c["total_tokens"])
        self.assertIsNone(c["tokens_per_verified_objective"])

    def test_no_verified_denominator(self):
        self.assertIsNone(cost_summary(sample(n=0))["tokens_per_verified_objective"])

    def test_instructions_versioned_distinct_and_compact(self):
        v3=PROMPT.read_text(encoding="utf-8")
        v2=PRIOR_PROMPT.read_text(encoding="utf-8")
        self.assertNotEqual(v3,v2)
        self.assertLess(len(v3),len(v2))
        self.assertIn("new,unspecified,unspecified",v3)


if __name__=="__main__":
    unittest.main()
