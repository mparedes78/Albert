import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import short_utterance_probe as p

class ProbeTests(unittest.TestCase):
    def test_full_mocked_run_paired_and_no_dispatch(self):
        cases=[("approve","Albert, sí"),("silence","")]
        class Worker:
            metadata={"provider":"cpu"}
            def __init__(self,engine): self.engine=engine
            def __enter__(self): return self
            def __exit__(self,*_): pass
            def send(self,r,event):
                if event=="FINISHED": return {"worker_peak_rss_bytes":1}
                return {"case_id":r["case_id"],"profile":r["profile"],
                        "text":cases[r["case_id"]-1][1],"inference_ms":1.0}
        def capture(device,ready):
            ready()
            return "CAPTURED",b"\0"*224000,"fixture",7000,100
        def normalize(t): return t.lower().replace(",","").replace("í","i").split()
        def score(rows,approval):
            for r in rows: r["exact_normalized"]=normalize(r["text"])==normalize(r["reference"])
            return {"approval_matches":sum(approval(r["text"]) for r in rows),"approval_cases":1,
                    "false_approvals":0,"wer":0,"median_inference_ms":1}
        modules={"capture":SimpleNamespace(capture_ready=capture),
                 "benchmark":SimpleNamespace(score=score,normalize=normalize),
                 "review_protocol":SimpleNamespace(addressed_approval=lambda t:t=="Albert, sí")}
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"result.json"
            with patch.dict(sys.modules,modules),patch.object(p,"Resident",Worker),patch.object(p,"CASES",cases),patch.object(sys,"argv",["probe","--output",str(out)]),patch("builtins.input",side_effect=["","s","","s"]),contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(p.main(),0)
            d=json.loads(out.read_text())
            self.assertEqual(d["paired_verified_cases"],2)
            self.assertFalse(d["dispatch_enabled"])
            self.assertEqual(len(d["profiles"]),8)
            for rows in d["profiles"].values():
                self.assertEqual(len(rows),2)
                self.assertEqual(rows[0]["audio_sha256"],d["captures"][0]["audio_sha256"])

if __name__=="__main__": unittest.main()
