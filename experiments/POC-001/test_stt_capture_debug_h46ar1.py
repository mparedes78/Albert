"""All STT results visible pre-routing in explicit dry-run diagnostics."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch

from active_conversation import run_active
from conversation_core import Conversation
from parakeet_agent import ParakeetTranscript
from test_conversation_r2 import response
from test_voice_conversation import audio
from voice_evidence import VoiceEvidence,MAX_ROWS


class CaptureDebugTests(unittest.TestCase):
    def fixture(self,debug):
        evidence=VoiceEvidence(True,review_debug=debug)
        real=Mock()
        session=Conversation(executor=lambda p:evidence.execute(p,real),clock=lambda:0)
        items=iter([audio("sí Albert"),audio("ambient private speech"),
                    ParakeetTranscript("NO_SPEECH",capture_reason="SPEECH_END"),
                    audio("Albert dame la cotización del dólar blue"),audio("tři"),
                    audio("Albert sí"),audio("Albert deja de escuchar")])
        output=[]
        with patch("conversation_core.request_local",return_value=response(
                {"intent":"research.exchange-rate","parameters":{"market":"blue"}})) as model:
            code=run_active(session,lambda idle,ready:next(items),clock=lambda:0,
                            evidence=evidence,review_debug=debug,emit=output.append)
        self.assertEqual(code,0)
        real.assert_not_called()
        model.assert_called_once()
        self.assertEqual(evidence.dispatch_attempts,1)
        with tempfile.TemporaryDirectory() as tmp,patch("voice_evidence.Path.home",return_value=Path(tmp)):
            data=json.loads(evidence.save(0).read_text())
        return data,output

    def test_debug_shows_before_filter_and_records_routes(self):
        data,output=self.fixture(True)
        records=data["capture_debug"]["records"]
        self.assertEqual(len(records),7)
        self.assertEqual([row["sequence"] for row in records],list(range(1,8)))
        self.assertEqual(records[0]["transcript"],"sí Albert")
        self.assertEqual(records[0]["route"],"IGNORED_NOT_ADDRESSED")
        self.assertEqual(records[1]["route"],"IGNORED_NOT_ADDRESSED")
        self.assertEqual(records[2]["status"],"NO_SPEECH")
        self.assertEqual(records[2]["route"],"INVALID_OR_MISSING_TRANSCRIPT")
        self.assertEqual(records[3]["route"],"DIALOGUE_TO_CORE")
        self.assertEqual(records[4]["context"],"REVIEW")
        self.assertEqual(records[4]["route"],"REVIEW_RETRY_CANDIDATE")
        self.assertEqual(records[5]["route"],"REVIEW_TO_CORE")
        self.assertEqual(records[6]["route"],"STOP")
        self.assertTrue(any("[stt-debug]" in x and "sí Albert" in x for x in output))
        self.assertTrue(any("[stt-debug]" in x and "NO_SPEECH" in x for x in output))
        self.assertFalse(data["capture_debug"]["truncated"])
        self.assertEqual(data["review_debug"]["records"][0]["transcript"],"tři")

    def test_normal_reports_and_console_exclude_ambient_text(self):
        data,output=self.fixture(False)
        self.assertNotIn("capture_debug",data)
        self.assertNotIn("review_debug",data)
        self.assertNotIn("ambient private speech",str(data))
        self.assertNotIn("ambient private speech"," ".join(output))
        self.assertNotIn("[stt-debug]"," ".join(output))

    def test_capture_debug_cap_and_text_limit(self):
        evidence=VoiceEvidence(True,review_debug=True)
        for _ in range(MAX_ROWS+1):
            evidence.capture(audio("x"*800),"IDLE")
        self.assertEqual(len(evidence.capture_rows),MAX_ROWS)
        self.assertEqual(len(evidence.capture_rows[0]["transcript"]),512)
        with tempfile.TemporaryDirectory() as tmp,patch("voice_evidence.Path.home",return_value=Path(tmp)):
            data=json.loads(evidence.save(0).read_text())
        self.assertTrue(data["capture_debug"]["truncated"])
        self.assertEqual(data["capture_counts"]["TRANSCRIBED"],MAX_ROWS+1)

    def test_no_debug_outside_simulation(self):
        with self.assertRaises(ValueError):
            VoiceEvidence(False,review_debug=True)
