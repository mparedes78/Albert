"""Explicit addressed approval, concise deterministic prompt and audit tests."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from active_conversation import addressed, review_input, run_active
from conversation_core import Conversation
from review_protocol import addressed_approval
from test_conversation_r2 import response
from test_voice_conversation import audio
from voice_evidence import VoiceEvidence

REQUEST="Albert, dame la cotización del dólar blue."
STOP="Albert deja de escuchar."


class ConfirmationProtocolTests(unittest.TestCase):
    def run_case(self,phrases,speaker=None):
        evidence=VoiceEvidence(True,review_debug=True)
        real=Mock()
        session=Conversation(executor=lambda plan:evidence.execute(plan,real),clock=lambda:0)
        items=iter(audio(text) for text in phrases)
        output=[]
        with patch("conversation_core.request_local",return_value=response(
            {"intent":"research.exchange-rate","parameters":{"market":"blue"}})) as model:
            code=run_active(session,lambda idle,ready:next(items),clock=lambda:0,
                            evidence=evidence,review_debug=True,speaker=speaker,emit=output.append)
        self.assertEqual(code,0)
        real.assert_not_called()
        return evidence,output,model

    def test_exact_natural_variants(self):
        for phrase in ("Albert sí","Albert, sí.","¡Albert, sí!","Albert, adelante.",
                       "Albert, de acuerdo.","Hola Albert, sí, confirmo.","Albert confirmó el pedido."):
            with self.subTest(phrase=phrase):
                self.assertTrue(addressed_approval(phrase))
                self.assertEqual(review_input(phrase,addressed(phrase)),"s")

    def test_no_mixed_script_symbols_or_ambiguous_approval(self):
        for phrase in ("sí","Albert ¿sí?","Albert sí pero no","Albert, sí 不",
                       "Albert, sí👍","Albert, sí + no","Albert, sí. No.",
                       "Albert, sí 1","Albert, sí\u200b","Albert, confirmado.",
                       "Albert sí?","Albert no confirma","Albert sí/adelante"):
            with self.subTest(phrase=phrase):
                self.assertFalse(addressed_approval(phrase))
                self.assertNotEqual(review_input(phrase,addressed(phrase)),"s")

    def test_yes_and_no_have_expected_effects(self):
        for phrase,decision,count in (("Albert sí","ACCEPTED",1),("Albert no","CANCELLED",0),
                                       ("Albert adelante","ACCEPTED",1),("Albert de acuerdo","ACCEPTED",1)):
            with self.subTest(phrase=phrase):
                evidence,_,model=self.run_case([REQUEST,phrase,STOP])
                model.assert_called_once()
                self.assertEqual(evidence.dispatch_attempts,count)
                self.assertEqual(evidence.review_counts[decision],1)

    def test_owner_asr_failure_retry_then_short_yes(self):
        e,_,model=self.run_case([REQUEST,"tři","Albert sí","Albert sí",STOP])
        model.assert_called_once()
        self.assertEqual(e.dispatch_attempts,1)
        self.assertEqual(e.review_counts["AMBIGUOUS_RETRY"],1)
        self.assertEqual(e.review_counts["ACCEPTED"],1)
        self.assertEqual(e.review_rows[0]["transcript"],"tři")
        self.assertEqual(e.review_rows[0]["preview"],e.review_rows[1]["preview"])

    def test_bare_yes_not_authorization_and_negative_after_retry(self):
        e,_,_=self.run_case([REQUEST,"Sí","Albert no","Albert sí",STOP])
        self.assertEqual(e.dispatch_attempts,0)
        self.assertEqual(e.review_counts["AMBIGUOUS_RETRY"],1)
        self.assertEqual(e.review_counts["CANCELLED"],1)

    def test_prompt_has_full_preview_and_natural_addressed_choices(self):
        speaker=Mock(return_value=True)
        e,_,_=self.run_case([REQUEST,"tři","Albert sí",STOP],speaker)
        prompt=speaker.call_args_list[0].args[0]
        retry_prompt=speaker.call_args_list[1].args[0]
        self.assertEqual(prompt,"Consultar cotización del dólar blue. Decí Albert, sí o Albert, no.")
        self.assertIn("Consultar cotización del dólar blue",retry_prompt)
        self.assertIn("Albert, sí o Albert, no",retry_prompt)
        self.assertNotIn("[s/N",prompt)
        self.assertEqual(e.dispatch_attempts,1)

    def test_interrupt_during_result_keeps_row_and_separate_outcome(self):
        speaker=Mock(side_effect=[True,KeyboardInterrupt()])
        e,_,_=self.run_case([REQUEST,"Albert sí"],speaker)
        self.assertEqual(e.dispatch_attempts,1)
        self.assertEqual(e.dispatch_statuses["FIXTURE"],1)
        self.assertEqual(e.turn_counts["AGENT_RESULT"],1)
        self.assertEqual(e.rows[-1]["speech_status"],"INTERRUPTED")
        with tempfile.TemporaryDirectory() as tmp,patch("voice_evidence.Path.home",return_value=Path(tmp)):
            report=json.loads(e.save(0).read_text())
        self.assertEqual(report["session_end"],"INTERRUPTED")
        self.assertEqual(report["review_protocol_version"],"1.0")

    def test_interrupt_during_retry_does_not_dispatch(self):
        e,_,_=self.run_case([REQUEST,"tři"],Mock(side_effect=[True,KeyboardInterrupt()]))
        self.assertEqual(e.dispatch_attempts,0)
        self.assertEqual(e.turn_counts["CONFIRM_RETRY"],1)
        self.assertEqual(e.rows[-1]["speech_status"],"INTERRUPTED")
