"""Offline regression for voice input and typed-only action authorization."""
import unittest
from unittest.mock import Mock

from albert import Intent,Result
from conversation_core import Conversation,Plan
from parakeet_agent import ParakeetTranscript
from voice_conversation import run_session


def audio(text,reason="SPEECH_END"):
    return ParakeetTranscript("TRANSCRIBED",text=text,capture_reason=reason)


def reply(kind,text="",intent="none",query=""):
    return {"kind":kind,"reply":text,"intent":intent,"query":query}


class VoiceConversationTests(unittest.TestCase):
    def run_loop(self,session,inputs,heard,adaptive=True):
        listener=Mock(side_effect=heard)
        reader=Mock(side_effect=inputs)
        output=[]
        self.assertEqual(run_session(session,listener,adaptive=adaptive,read=reader,emit=output.append),0)
        return listener,reader,output

    def test_contextual_music_voice_then_typed_confirmation(self):
        model=Mock(side_effect=[reply("CHAT","¡Hola!"),reply("CLARIFY","¿Qué música?"),
            reply("PROPOSE",intent="media.search",query="Queen")])
        execute=Mock(return_value=Result("SUCCESS","fixture"))
        session=Conversation(model,execute)
        listener,reader,output=self.run_loop(session,["","","","s","salir"],
            [audio("Hola Albert"),audio("Quiero escuchar música"),audio("Queen")])
        self.assertEqual(listener.call_count,3)
        self.assertIn("confirmación escrita",reader.call_args_list[3].args[0])
        execute.assert_called_once_with(Plan(Intent.MEDIA_SEARCH,"Queen"))
        self.assertTrue(any("Max [reconocido]: Queen" in line for line in output))

    def test_empty_confirmation_cancels_without_capture(self):
        model=Mock(return_value=reply("PROPOSE",intent="media.open-youtube"))
        execute=Mock()
        session=Conversation(model,execute)
        listener,_,output=self.run_loop(session,["","","salir"],[audio("Albert, abrí YouTube")])
        listener.assert_called_once()
        execute.assert_not_called()
        self.assertTrue(any("cancelado" in line for line in output))

    def test_capture_failure_preserves_pending_clarification_context(self):
        model=Mock(side_effect=[reply("CLARIFY","¿Qué artista?"),reply("PROPOSE",intent="media.search",query="Queen")])
        execute=Mock()
        session=Conversation(model,execute)
        listener,_,output=self.run_loop(session,["","","","n","salir"],
            [audio("Quiero escuchar música"),ParakeetTranscript("CAPTURE_FAILED",capture_reason="native-capture-overflow"),audio("Queen")])
        self.assertEqual(listener.call_count,3)
        self.assertEqual(model.call_count,2)
        self.assertTrue(any("El contexto no cambió" in line for line in output))
        self.assertEqual([entry["content"] for entry in model.call_args.args[0] if entry["role"]=="user"],
                         ["Quiero escuchar música","Queen"])
        execute.assert_not_called()

    def test_truncated_endpoint_never_reaches_model(self):
        model=Mock()
        session=Conversation(model,Mock())
        self.run_loop(session,["","salir"],[audio("Albert buscá",reason="MAX_DURATION")])
        model.assert_not_called()
        session.executor.assert_not_called()

    def test_punctuation_hallucination_never_reaches_model(self):
        model=Mock()
        session=Conversation(model,Mock())
        self.run_loop(session,["","salir"],[audio("...")])
        model.assert_not_called()

    def test_fixed_window_explicit_diagnostic(self):
        model=Mock(return_value=reply("CHAT","Hola"))
        session=Conversation(model,Mock())
        self.run_loop(session,["","salir"],[audio("Hola",reason="PARAKEET_FIXED_WINDOW")],adaptive=False)
        model.assert_called_once()

    def test_keyboard_exit(self):
        session=Conversation(Mock(),Mock())
        read=Mock(side_effect=KeyboardInterrupt)
        listener=Mock()
        self.assertEqual(run_session(session,listener,read=read,emit=Mock()),0)
        listener.assert_not_called()

    def test_typed_rejection_and_correction(self):
        model=Mock(side_effect=[reply("PROPOSE",intent="media.search",query="Queen"),
            reply("PROPOSE",intent="media.search",query="Beatles")])
        execute=Mock(return_value=Result("SUCCESS","fixture"))
        session=Conversation(model,execute)
        listener,_,_=self.run_loop(session,["","Mejor Beatles","s","salir"],[audio("Quiero música de Queen")])
        listener.assert_called_once()
        execute.assert_called_once_with(Plan(Intent.MEDIA_SEARCH,"Beatles"))
