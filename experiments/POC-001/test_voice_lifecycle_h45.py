"""H4.5 review routing, no stale authorization and bounded private evidence."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch

from active_conversation import run_active,review_input,addressed
from conversation_core import Conversation,Plan
from albert import Intent,Result
from voice_evidence import VoiceEvidence,MAX_ROWS
from test_voice_conversation import audio
from test_conversation_r2 import response


class VoiceLifecycleTests(unittest.TestCase):
    def run_fixture(self,phrases,transport,speaker=None,dry=False,now=None):
        now=now if now is not None else [0]
        actual=Mock(return_value=Result("SUCCESS","fixture"))
        evidence=VoiceEvidence(dry)
        s=Conversation(executor=lambda plan:evidence.execute(plan,actual),clock=lambda:now[0])
        output=[]
        items=iter(phrases)
        def listener(idle,ready):
            item=next(items)
            ready(0)
            if isinstance(item,tuple):
                now[0]=item[0]
                item=item[1]
            return item
        with patch("conversation_core.request_local",transport):
            code=run_active(s,listener,speaker=speaker,metrics=True,clock=lambda:now[0],
                            emit=output.append,evidence=evidence)
        self.assertEqual(code,0)
        return actual,evidence,s,output

    def test_correction_requires_address(self):
        for text,expected in [
            ("Albert, mejor Queen.","mejor Queen."),
            ("Albert, no, mejor Queen.","Mejor Queen."),
            ("mejor Queen.",None),
            ("Albert, ¿mejor Queen?",None),
            ("Albert, ¿confirmo",None),
            ("Albert, ¿mejor Queen",None),
            ("Albert, confirmo.","s"),
            ("Albert, confirmo y cambia esto",None),
            ("Albert, no.","n"),
            ("cancelar","n")]:
            with self.subTest(text=text):
                self.assertEqual(review_input(text,addressed(text)),expected)

    def test_clarify_correct_confirm_and_duplicate(self):
        transport=Mock(return_value=response({"intent":"media.search","parameters":{}}))
        actual,evidence,s,output=self.run_fixture([
            audio("Albert, quiero escuchar música."),audio("Ramones."),
            audio("Albert, mejor Queen."),audio("Albert, confirmo."),
            audio("Albert, confirmo."),audio("Albert, deja de escuchar.")],transport)
        actual.assert_called_once_with(Plan(Intent.MEDIA_SEARCH,"Queen"))
        transport.assert_called_once()
        self.assertEqual(evidence.turn_counts["CONFIRM"],2)
        self.assertEqual(evidence.turn_counts["NO_PENDING"],1)
        self.assertFalse(s.pending)

    def test_ambient_correction_revokes(self):
        transport=Mock(return_value=response({"intent":"media.search","parameters":{"query":"Queen"}}))
        actual,evidence,_,_=self.run_fixture([
            audio("Albert, buscame Queen en YouTube."),audio("mejor Ramones."),
            audio("Albert, confirmo."),audio("Albert, deja de escuchar.")],transport)
        actual.assert_not_called()
        self.assertEqual(evidence.turn_counts["CANCELLED"],1)
        transport.assert_called_once()

    def test_invalid_correction_revokes(self):
        transport=Mock(return_value=response({"intent":"media.search","parameters":{"query":"Queen"}}))
        actual,evidence,_,_=self.run_fixture([
            audio("Albert, buscame Queen en YouTube."),audio("Albert, mejor no."),
            audio("Albert, confirmo."),audio("Albert, deja de escuchar.")],transport)
        actual.assert_not_called()
        self.assertEqual(evidence.turn_counts["REJECTED"],1)

    def test_addressed_cancel_while_pending(self):
        transport=Mock(return_value=response({"intent":"media.search","parameters":{"query":"Queen"}}))
        actual,evidence,_,_=self.run_fixture([
            audio("Albert, buscame Queen en YouTube."),audio("Albert, cancelá."),
            audio("Albert, confirmo."),audio("Albert, deja de escuchar.")],transport)
        actual.assert_not_called()
        self.assertEqual(evidence.turn_counts["CANCELLED"],1)

    def test_cancel_incomplete(self):
        transport=Mock(return_value=response({"intent":"media.search","parameters":{}}))
        actual,evidence,_,_=self.run_fixture([
            audio("Albert, quiero escuchar música."),audio("cancelar"),
            audio("Albert, confirmo."),audio("Albert, deja de escuchar.")],transport)
        actual.assert_not_called()
        self.assertEqual(evidence.turn_counts["CANCELLED"],1)
        transport.assert_called_once()

    def test_failed_preview_revokes_before_confirmation(self):
        transport=Mock(return_value=response({"intent":"media.search","parameters":{"query":"Queen"}}))
        actual,evidence,_,_=self.run_fixture([
            audio("Albert, buscame Queen en YouTube."),audio("Albert, confirmo."),
            audio("Albert, deja de escuchar.")],transport,speaker=Mock(return_value=False))
        actual.assert_not_called()
        self.assertEqual(evidence.rows[0]["speech_status"],"FAILED")
        self.assertEqual(evidence.turn_counts["CANCELLED"],1)

    def test_corrected_offer_has_new_deadline(self):
        transport=Mock(return_value=response({"intent":"media.search","parameters":{"query":"Queen"}}))
        actual,evidence,_,_=self.run_fixture([
            audio("Albert, buscame Queen en YouTube."),(19,audio("Albert, mejor Ramones.")),
            (38,audio("Albert, confirmo.")),audio("Albert, deja de escuchar.")],transport)
        actual.assert_called_once_with(Plan(Intent.MEDIA_SEARCH,"Ramones"))

    def test_late_correction_does_not_restore_offer(self):
        transport=Mock(return_value=response({"intent":"media.search","parameters":{"query":"Queen"}}))
        actual,evidence,_,_=self.run_fixture([
            audio("Albert, buscame Queen en YouTube."),(21,audio("Albert, mejor Ramones.")),
            audio("Albert, confirmo."),audio("Albert, deja de escuchar.")],transport)
        actual.assert_not_called()
        transport.assert_called_once()

    def test_dry_run_counts_but_never_dispatches(self):
        transport=Mock(return_value=response({"intent":"hardware.status","parameters":{}}))
        actual,evidence,_,_=self.run_fixture([
            audio("Albert, cuánta RAM tenemos disponible."),audio("Albert, confirmo."),
            audio("Albert, deja de escuchar.")],transport,dry=True)
        actual.assert_not_called()
        self.assertEqual(evidence.dispatch_attempts,1)

    def test_report_has_no_transcript_or_query(self):
        text="very private words"
        heard=audio(text)
        e=VoiceEvidence(True)
        e.capture(heard)
        for _ in range(MAX_ROWS+1):
            e.turn("CHAT",heard,1,2,"COMPLETED",3,4)
        with tempfile.TemporaryDirectory() as tmp,patch("voice_evidence.Path.home",return_value=Path(tmp)):
            path=e.save(0)
            raw=path.read_text()
            data=json.loads(raw)
            self.assertNotIn(text,raw)
            self.assertTrue(data["rows_truncated"])
            self.assertEqual(len(data["rows"]),MAX_ROWS)
            self.assertEqual(path.stat().st_mode&0o777,0o600)

    def test_real_executor_failure_counted(self):
        evidence=VoiceEvidence(False)
        executor=Mock(return_value=Result("FAILED","fixture"))
        evidence.execute(Plan(Intent.HARDWARE),executor)
        self.assertEqual(evidence.dispatch_attempts,1)
        self.assertEqual(evidence.dispatch_failures,1)
