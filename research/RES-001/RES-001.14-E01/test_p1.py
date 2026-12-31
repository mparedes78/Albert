"""Offline checks of P1 accounting, not model quality."""
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
from collections import Counter

from run_p1 import (
    ARMS, CASES, Context, Intent, LlamaCppInterpreter, Recorder, run_case,
    run, scope_complete, should_preempt, summarize, token_total, CONTROLS,
)


def transport_for(*intents):
    queue = iter(intents)
    def transport(payload, port):
        intent = next(queue)
        return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(
            {"operation": intent[0], "target": intent[1], "measure": intent[2]})}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 12}}
    return transport


class P1Tests(unittest.TestCase):
    def test_corpus(self):
        self.assertEqual(len({c.id for c in CASES}), 24)
        self.assertEqual(Counter(c.group for c in CASES),
                         dict.fromkeys(("explicit", "underspecified", "contextual", "ambiguous"), 6))
        self.assertEqual(sum(c.prior is not None for c in CASES), 6)

    def test_visible_scope(self):
        self.assertTrue(scope_complete("RAM libre", None))
        self.assertTrue(scope_complete("VRAM total", None))
        self.assertFalse(scope_complete("RAM o VRAM libre", None))
        self.assertFalse(scope_complete("RAM total o libre", None))
        self.assertFalse(scope_complete("memoria libre", None))
        self.assertTrue(scope_complete("disponible", Context("ram", "total")))
        for arm in ARMS:
            for text in CONTROLS:
                self.assertFalse(should_preempt(arm, text, None))

    def case(self, index, arm, *intents):
        with tempfile.TemporaryDirectory() as folder:
            rec = Recorder(transport_for(*intents))
            return run_case(CASES[index], arm, LlamaCppInterpreter(18081, rec), rec, Path(folder))

    def test_direct_then_recovered(self):
        r = self.case(0, ARMS[0], ("new", "vram", "total"), ("refine", "ram", "total"))
        self.assertEqual((r["accepted_at"], r["exchanges"], r["executions"]), (1, 1, 2))
        self.assertEqual(r["prompt_tokens"], 200)
        s = summarize([r])
        self.assertEqual((s["P_A"], s["C0"], s["R0"], s["recovery_rate"]), ([0, 1, 1], 1, 1, 1))

    def test_preemptive(self):
        r = self.case(6, ARMS[1], ("new", "ram", "available"))
        self.assertEqual((r["accepted_at"], r["direct_execution"], r["exchanges"]), (1, False, 1))
        self.assertEqual(summarize([r])["R0"], None)

    def test_context_identity(self):
        r = self.case(12, ARMS[0], ("refine", "unspecified", "available"))
        self.assertEqual(r["accepted_at"], 0)
        r = self.case(12, ARMS[0], ("new", "ram", "available"),
                      ("refine", "ram", "available"), ("refine", "ram", "available"))
        self.assertIsNone(r["accepted_at"])

    def test_unknown_tokens(self):
        self.assertIsNone(token_total([{"reply": {}}], "prompt_tokens"))
        self.assertEqual(token_total([], "prompt_tokens"), 0)

    def test_full_offline_pairing(self):
        def fake(payload, port):
            text = json.loads(payload["messages"][1]["content"])
            operation = "refine" if text["context"] else "new"
            return transport_for((operation, "ram", "total"))(payload, port)
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "evidence"
            s = run(out, 18081, fake, {"mode": "offline-test"})
            self.assertTrue(s["measurement_valid"])
            self.assertEqual(len(s["records"]), 48)
            self.assertEqual(len(s["controls"]), 8)
            for arm in ARMS:
                m = s["arms"][arm]
                self.assertEqual(m["n"], 24)
                self.assertEqual(m["P_A"], sorted(m["P_A"]))
                self.assertLessEqual(m["model_calls"], 72)
            with zipfile.ZipFile(out.with_suffix(".zip")) as archive:
                self.assertEqual(len(archive.namelist()), 57)
                self.assertIsNone(archive.testzip())

if __name__ == "__main__":
    unittest.main()
