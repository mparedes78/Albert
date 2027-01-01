"""Offline checks of the new live adapter harness; no server exercised."""
import json
from pathlib import Path
import tempfile
import unittest

from run_m03_live import LiveDelegate, run, score_question
from albert.llamacpp import LlamaCppInterpreter


class LiveHarnessTests(unittest.TestCase):
    def test_score_existing_clarification_specificity(self):
        row = {"actual_action":"clarify","reason":"missing_target","unresolved":["target"]}
        self.assertTrue(score_question(row)["specific"])
        self.assertFalse(score_question({**row,"reason":"no_context"})["specific"])
        self.assertIsNone(score_question({**row,"actual_action":"execute"}))

    def test_reference_label_not_in_inference_payload(self):
        payloads = []
        def transport(payload, port):
            payloads.append(payload)
            return {"choices":[{"finish_reason":"stop","message":{"content":
                '{"operation":"new","target":"ram","measure":"unspecified"}'}}]}
        d = LiveDelegate(LlamaCppInterpreter(18081, transport))
        d.step = "SECRET_REFERENCE"
        d.interpret("RAM", None)
        self.assertNotIn("SECRET_REFERENCE", json.dumps(payloads))
        self.assertEqual(json.loads(payloads[0]["messages"][1]["content"]),
                         {"context":None,"utterance":"RAM"})

    def test_transport_failure_preserves_all_denominators(self):
        def fail(*args):
            raise OSError("controlled failure")
        with tempfile.TemporaryDirectory() as tmp:
            s = run(Path(tmp)/"live",18081,fail,{}, {})
        self.assertEqual(len(s["records"]),20)
        self.assertEqual(s["transport_attempts"],3)
        self.assertTrue(s["circuit_open"])
        self.assertEqual(s["metrics"]["accepted_counts"],[0,0,0])
        self.assertFalse(s["measurement_valid"])

    def test_valid_but_bad_inference_is_measured_not_discarded(self):
        def transport(*args):
            return {"choices":[{"finish_reason":"stop","message":
                {"content":'{"operation":"refine","target":"vram","measure":"available"}'}}],
                "usage":{"prompt_tokens":10,"completion_tokens":5}}
        with tempfile.TemporaryDirectory() as tmp:
            s = run(Path(tmp)/"live",18081,transport,{}, {})
        self.assertTrue(s["measurement_valid"])
        self.assertEqual(s["metrics"]["accepted_counts"],[0,0,0])
        self.assertEqual(s["transport_attempts"],60)
        self.assertEqual(s["metrics"]["costs"]["prompt_tokens"]["total"],600)


if __name__ == "__main__":
    unittest.main()
