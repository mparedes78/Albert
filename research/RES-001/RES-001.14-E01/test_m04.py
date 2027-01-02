"""Offline checks using synthetic replies only."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import run_m04 as lab


class Pilot(unittest.TestCase):
    def collect(self, send):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "offline.zip"
            with contextlib.redirect_stdout(io.StringIO()):
                result = lab.run(path, {}, "offline", send)
            with zipfile.ZipFile(path) as z:
                seal = json.loads(z.read("SHA256SUMS.json"))
                self.assertEqual(set(z.namelist()), set(seal) | {"SHA256SUMS.json"})
                for key, digest in seal.items():
                    self.assertEqual(lab.sha(z.read(key)), digest)
                self.assertEqual(result, json.loads(z.read("summary.json")))
            return result

    def test_visible_inputs_and_usage(self):
        seen = []
        def send(payload, port):
            seen.append(payload)
            return {"choices":[{"finish_reason":"stop","message":{"content":
                    '{"decision":"answer","response":"Example"}'}}],
                    "usage":{"prompt_tokens":100,"completion_tokens":20}}
        s = self.collect(send)
        self.assertEqual((s["calls"], s["parsed"], s["total_tokens"]), (12,12,1440))
        cases, prompt = lab.inputs()
        for (_, request, context), call in zip(cases, seen):
            system, user = call["messages"]
            self.assertEqual(system["content"], prompt)
            self.assertEqual(json.loads(user["content"]), {"request":request,"context":context})
        self.assertLess(s["label_matches_pending_review"], 12)

    def test_errors_and_budget(self):
        def fail(*args):
            raise OSError("offline")
        s = self.collect(fail)
        self.assertEqual(s["calls"], 3)
        self.assertEqual(sum(r["status"] == "skipped" for r in s["records"]), 9)
        self.assertFalse(s["transport_complete"])
        self.assertIsNone(s["total_tokens"])

    def test_bad_reply_retained(self):
        s = self.collect(lambda *_: {"choices":[]})
        self.assertEqual(s["parsed"], 0)
        self.assertEqual(len(s["records"]), 12)
        self.assertTrue(all(r["status"] == "invalid_output" for r in s["records"]))
        self.assertIsNone(s["total_tokens"])

    def test_truncated_reply_rejected(self):
        with self.assertRaises(ValueError):
            lab.parse({"choices":[{"finish_reason":"length","message":{"content":
                      '{"decision":"answer","response":"Example"}'}}]})
