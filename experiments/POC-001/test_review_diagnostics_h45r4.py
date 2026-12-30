"""Unknown short fragments only reprompt; debug text requires explicit dry-run opt-in."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch

from active_conversation import run_active,review_retry_candidate,addressed,review_input
from albert import Intent
from conversation_core import Conversation,Plan
from voice_evidence import VoiceEvidence,MAX_ROWS
from test_voice_conversation import audio
from test_conversation_r2 import response


class ReviewDiagnosticsTests(unittest.TestCase):
    def run_case(self,phrases,debug=True):
        evidence=VoiceEvidence(True,review_debug=debug)
        executor=Mock()
        session=Conversation(executor=lambda plan:evidence.execute(plan,executor),clock=lambda:0)
        listener=iter(audio(x) for x in phrases)
        output=[]
        with patch("conversation_core.request_local",return_value=response(
            {"intent":"research.exchange-rate","parameters":{"market":"blue"}})) as model:
            self.assertEqual(run_active(session,lambda idle,ready:next(listener),clock=lambda:0,
                evidence=evidence,review_debug=debug,emit=output.append),0)
        executor.assert_not_called()
        return evidence,output,model

    def test_owner_exact_failure_and_recovery(self):
        evidence,output,model=self.run_case(["Albert, dame la cotización del dólar blue.","tři",
            "Albert confirmó.","Albert confirma.","Albert deja de escuchar."])
        model.assert_called_once()
        self.assertEqual(evidence.dispatch_attempts,1)
        self.assertEqual(evidence.dispatch_statuses["FIXTURE"],1)
        self.assertEqual(evidence.review_counts["AMBIGUOUS_RETRY"],1)
        self.assertEqual(evidence.review_counts["ACCEPTED"],1)
        self.assertEqual(evidence.review_rows[0]["transcript"],"tři")
        self.assertEqual(evidence.review_rows[0]["preview"],"Consultar cotización del dólar blue.")
        self.assertTrue(any("Sigue pendiente: Consultar cotización del dólar blue." in x for x in output))

    def test_generic_unicode_fragment_never_authorizes(self):
        for text in ("tři","oui","sim","はい","eh","Albert, tři"):
            with self.subTest(text=text):
                self.assertIsNone(review_input(text,addressed(text)))
                self.assertTrue(review_retry_candidate(text,addressed(text)))

    def test_unrelated_long_input_not_retry_candidate(self):
        for text in ("mejor Ramones","Albert no confirmo","Albert sí pero Beatles","quiero cambiar","你好 世界"):
            self.assertFalse(review_retry_candidate(text,addressed(text)))

    def test_new_cancellation_keywords_have_priority(self):
        for text in ("pará","Albert basta","negativo","rechazo"):
            self.assertEqual(review_input(text,addressed(text)),"n")

    def test_debug_not_saved_without_opt_in(self):
        for enabled in (False,True):
            e=VoiceEvidence(True,review_debug=enabled)
            e.review("AMBIGUOUS_RETRY",audio("private-review"),"private-preview")
            with tempfile.TemporaryDirectory() as tmp,patch("voice_evidence.Path.home",return_value=Path(tmp)):
                data=json.loads(e.save(0).read_text())
            self.assertEqual("review_debug" in data,enabled)
            self.assertEqual("private-review" in json.dumps(data),enabled)
            self.assertEqual("private-preview" in json.dumps(data),enabled)

    def test_debug_rejected_outside_dry_run(self):
        with self.assertRaises(ValueError):
            VoiceEvidence(False,review_debug=True)

    def test_debug_rows_bounded(self):
        e=VoiceEvidence(True,review_debug=True)
        for _ in range(MAX_ROWS+2):
            e.review("AMBIGUOUS_RETRY",audio("x"*800),"y"*2000)
        self.assertEqual(len(e.review_rows),MAX_ROWS)
        self.assertEqual(len(e.review_rows[0]["transcript"]),512)
        self.assertEqual(len(e.review_rows[0]["preview"]),1024)
        with tempfile.TemporaryDirectory() as tmp,patch("voice_evidence.Path.home",return_value=Path(tmp)):
            self.assertTrue(json.loads(e.save(0).read_text())["review_debug"]["truncated"])

    def test_unknown_fragment_without_confirmation_no_dispatch(self):
        e,_,_=self.run_case(["Albert dame la cotización del dólar blue.","tři","tři",
                            "Albert confirmo.","Albert deja de escuchar."])
        self.assertEqual(e.dispatch_attempts,0)
        self.assertEqual(e.review_counts["RETRY_EXHAUSTED"],1)
