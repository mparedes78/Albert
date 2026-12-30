"""Offline tests for explicit, bounded voice confirmation."""
import unittest
from unittest.mock import Mock

from albert import Intent,Result
from conversation_core import Conversation,Plan,Turn
from parakeet_agent import ParakeetTranscript
from test_voice_conversation import audio,reply
from voice_conversation import run_session,confirmed_voice,spoken_message


class VoiceConfirmationTests(unittest.TestCase):
    def session(self,clock=None):
        options={} if clock is None else {"clock":clock}
        return Conversation(Mock(return_value=reply("PROPOSE",intent="media.search",query="Queen")),
                            Mock(return_value=Result("SUCCESS","fixture")),**options)

    def loop(self,session,heard,inputs=None):
        listener=Mock(side_effect=heard)
        output=[]
        run_session(session,listener,read=Mock(side_effect=inputs or ["","","salir"]),
                    emit=output.append,voice_confirm=True)
        return listener,output

    def test_exact_spoken_yes(self):
        session=self.session()
        self.loop(session,[audio("Quiero música de Queen"),audio("Sí.")])
        session.executor.assert_called_once_with(Plan(Intent.MEDIA_SEARCH,"Queen"))

    def test_no_action_before_confirmation_capture(self):
        session=self.session()
        captures=iter([audio("Música de Queen"),audio("Confirmo")])
        def listen():
            session.executor.assert_not_called()
            return next(captures)
        run_session(session,listen,read=Mock(side_effect=["","","salir"]),emit=Mock(),voice_confirm=True)
        session.executor.assert_called_once()

    def test_spoken_no_cancels(self):
        session=self.session()
        self.loop(session,[audio("Música de Queen"),audio("No.")])
        session.executor.assert_not_called()

    def test_ambiguous_and_negated_confirmation_never_authorizes(self):
        for text in ("Sí, pero Beatles","No confirmo","Podría ser","s","Sí o no","¿Sí?","Confirmo que no",""):
            with self.subTest(text=text):
                self.assertEqual(confirmed_voice(text),"n")

    def test_failed_or_truncated_capture_cancels(self):
        for heard in (ParakeetTranscript("CAPTURE_FAILED"),audio("Sí",reason="MAX_DURATION")):
            with self.subTest(heard=heard):
                session=self.session()
                self.loop(session,[audio("Música de Queen"),heard])
                session.executor.assert_not_called()
                self.assertIsNone(session.pending)

    def test_expired_voice_confirmation_cannot_execute(self):
        # Use a mutable clock so only confirmation advances time.
        now=[0]
        session=self.session(lambda:now[0])
        captures=iter([audio("Música de Queen"),audio("Sí")])
        def listen():
            item=next(captures)
            if item.text=="Sí":
                now[0]=121
            return item
        run_session(session,listen,read=Mock(side_effect=["","","salir"]),emit=Mock(),voice_confirm=True)
        session.executor.assert_not_called()

    def test_typed_confirmation_still_works(self):
        session=self.session()
        listener,_=self.loop(session,[audio("Música de Queen")],["","s","salir"])
        listener.assert_called_once()
        session.executor.assert_called_once()

    def test_fixed_window_not_allowed_for_voice_confirmation(self):
        with self.assertRaises(ValueError):
            run_session(self.session(),Mock(),adaptive=False,voice_confirm=True)

    def test_short_spoken_preview_preserves_search(self):
        turn=Turn("CONFIRM","Propuesta: Buscar en los resultados públicos de YouTube: Queen ¿Confirmás? [s/N o corregí el pedido]")
        self.assertEqual(spoken_message(turn,True),"¿Busco Queen en YouTube? Decí sí o no.")

    def test_ambiguous_voice_cancels_without_model_call(self):
        session=self.session()
        self.loop(session,[audio("Música de Queen"),audio("Sí, pero Beatles")])
        session.model.assert_called_once()
        session.executor.assert_not_called()
