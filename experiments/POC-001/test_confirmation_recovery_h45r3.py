"""Bounded retry of unrecognized confirmations, with immutable offer expiry."""
import unittest
from unittest.mock import Mock,patch
from active_conversation import run_active
from conversation_core import Conversation,Plan
from albert import Intent,Result
from parakeet_agent import ParakeetTranscript
from voice_evidence import VoiceEvidence
from test_voice_conversation import audio
from test_conversation_r2 import response

NO_SPEECH=ParakeetTranscript("NO_SPEECH",capture_reason="SPEECH_END",audio_ms=1240,
                             capture_ms=2067,transcription_ms=55)
REQUEST=audio("Albert, dame la cotización del dólar blue.")
CONFIRM=audio("Albert confirmó.")
STOP=audio("Albert deja de escuchar.")


class ConfirmationRecoveryTests(unittest.TestCase):
    def fixture(self,items,speaker=None):
        now=[0]
        executor=Mock(return_value=Result("SUCCESS","fixture"))
        evidence=VoiceEvidence(False)
        session=Conversation(executor=lambda plan:evidence.execute(plan,executor),clock=lambda:now[0])
        output=[]
        offers=[]
        iterator=iter(items)
        def listen(idle,ready):
            offers.append((session.lifecycle.offer,session.deadline,idle))
            received=next(iterator)
            ready(0)
            if isinstance(received,tuple):
                now[0]=received[0]
                return received[1]
            return received
        with patch("conversation_core.request_local",return_value=response(
            {"intent":"research.exchange-rate","parameters":{"market":"blue"}})) as model:
            code=run_active(session,listen,speaker=speaker,evidence=evidence,clock=lambda:now[0],
                            emit=output.append,review_debug=True)
        self.assertEqual(code,0)
        return executor,evidence,offers,output,model

    def test_owner_reproduction_retry_then_exact_confirmation(self):
        executor,evidence,offers,output,model=self.fixture([REQUEST,(3,NO_SPEECH),(8,CONFIRM),CONFIRM,STOP])
        executor.assert_called_once_with(Plan(Intent.EXCHANGE_RATE,"",(("market","blue"),)))
        model.assert_called_once()
        self.assertIs(offers[1][0],offers[2][0])
        self.assertEqual(offers[1][1],offers[2][1])
        self.assertEqual(offers[2][2],17)
        self.assertEqual(evidence.turn_counts["CONFIRM_RETRY"],1)
        self.assertEqual(evidence.review_counts["NO_SPEECH_RETRY"],1)
        self.assertEqual(evidence.review_counts["ACCEPTED"],1)
        row=next(row for row in evidence.rows if row["turn"]=="CONFIRM_RETRY")
        self.assertEqual(row["capture_status"],"NO_SPEECH")
        self.assertEqual(row["transcription_ms"],55)
        self.assertTrue(any("status=NO_SPEECH" in x and "NO_SPEECH_RETRY" in x for x in output))

    def test_retry_does_not_extend_deadline(self):
        executor,evidence,*_=self.fixture([REQUEST,(19,NO_SPEECH),(21,CONFIRM),STOP])
        executor.assert_not_called()
        self.assertEqual(evidence.review_counts["EXPIRED"],1)

    def test_bounded_retry_revokes_and_late_confirmation_cannot_execute(self):
        executor,evidence,*_=self.fixture([REQUEST,NO_SPEECH,NO_SPEECH,CONFIRM,STOP])
        executor.assert_not_called()
        self.assertEqual(evidence.review_counts["RETRY_EXHAUSTED"],1)
        self.assertEqual(evidence.turn_counts["CONFIRM_RETRY"],1)

    def test_ambient_yes_does_not_authorize_but_exact_followup_can(self):
        executor,evidence,*_=self.fixture([REQUEST,audio("Sí."),CONFIRM,STOP])
        executor.assert_called_once()
        self.assertEqual(evidence.review_counts["AMBIGUOUS_RETRY"],1)

    def test_unrelated_or_contradictory_text_revokes(self):
        for phrase in ("Albert sí pero no", "mejor Ramones", "Albert no confirmo", "quiero cerrar otra cosa"):
            with self.subTest(phrase=phrase):
                executor,evidence,*_=self.fixture([REQUEST,audio(phrase),CONFIRM,STOP])
                executor.assert_not_called()
                self.assertEqual(evidence.review_counts["AMBIGUOUS_REVOKED"],1)

    def test_negative_after_retry(self):
        executor,evidence,*_=self.fixture([REQUEST,NO_SPEECH,audio("No."),CONFIRM,STOP])
        executor.assert_not_called()
        self.assertEqual(evidence.review_counts["CANCELLED"],1)

    def test_retry_playback_failure_revokes(self):
        speaker=Mock(side_effect=[True,False])
        executor,evidence,*_=self.fixture([REQUEST,NO_SPEECH,CONFIRM,STOP],speaker)
        executor.assert_not_called()
        self.assertEqual(evidence.review_counts["PLAYBACK_FAILED"],1)

    def test_incomplete_transcript_cannot_authorize(self):
        executor,evidence,*_=self.fixture([REQUEST,audio("Albert confirmo",reason="MAX_DURATION"),CONFIRM,STOP])
        executor.assert_not_called()
        self.assertEqual(evidence.review_counts["INVALID_CAPTURE"],1)

    def test_invalid_review_counts_are_not_persisted(self):
        e=VoiceEvidence(True)
        e.review("private utterance")
        self.assertEqual(dict(e.review_counts),{"OTHER":1})
