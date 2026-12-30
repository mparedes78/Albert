"""Offline tests for synchronous, optional conversational speech output."""
import unittest
from unittest.mock import Mock,patch

from albert import Intent,Result
from conversation_core import Conversation,Plan,Turn
from voice_conversation import run_session,spoken_message,main
from test_voice_conversation import audio,reply


class SpeechDialogueTests(unittest.TestCase):
    def test_order_capture_speech_then_next_prompt(self):
        events=[]
        entries=iter(["","","s","salir"])
        captures=iter([audio("Quiero escuchar música"),audio("Queen")])
        def read(prompt):
            events.append("prompt")
            return next(entries)
        def listen():
            events.append("capture")
            return next(captures)
        def say(text):
            events.append("speech")
            return True
        def execute(plan):
            events.append("execute")
            self.assertEqual(plan,Plan(Intent.MEDIA_SEARCH,"Queen"))
            return Result("SUCCESS","Resultados públicos abiertos.")
        session=Conversation(Mock(side_effect=[reply("CLARIFY","¿Qué artista?"),
                              reply("PROPOSE",intent="media.search",query="Queen")]),execute)
        run_session(session,listen,read=read,emit=Mock(),speaker=say)
        self.assertEqual(events,["prompt","capture","speech","prompt","capture","speech","prompt","execute","speech","prompt","speech"])

    def test_proposal_spoken_with_exact_query(self):
        turn=Turn("CONFIRM","Propuesta: Buscar en los resultados públicos de YouTube: Queen ¿Confirmás? [s/N o corregí el pedido]")
        self.assertEqual(spoken_message(turn),"Propuesta: Buscar en los resultados públicos de YouTube: Queen. ¿Confirmás por escrito?")

    def test_failure_falls_back_to_text_once(self):
        speaker=Mock(return_value=False)
        output=[]
        session=Conversation(Mock(return_value=reply("CHAT","Hola")),Mock())
        run_session(session,Mock(),read=Mock(side_effect=["hola","cómo estás","salir"]),emit=output.append,speaker=speaker)
        speaker.assert_called_once_with("Hola")
        self.assertTrue(any("Continúo por texto" in line for line in output))
        self.assertEqual(sum(line=="Albert [conversación]: Hola" for line in output),2)

    def test_exception_does_not_dispatch_or_stop_dialogue(self):
        speaker=Mock(side_effect=OSError("runtime failure"))
        session=Conversation(Mock(return_value=reply("PROPOSE",intent="media.open-youtube")),Mock())
        run_session(session,Mock(),read=Mock(side_effect=["Abrí YouTube","n","salir"]),emit=Mock(),speaker=speaker)
        speaker.assert_called_once()
        session.executor.assert_not_called()

    def test_long_text_does_not_truncate_into_misleading_result(self):
        self.assertEqual(spoken_message(Turn("AGENT_RESULT","x"*1201)),
                         "El detalle completo está en pantalla. Revisalo antes de responder.")

    def test_agent_result_spoken_verbatim_normalized(self):
        self.assertEqual(spoken_message(Turn("AGENT_RESULT","Resultados abiertos.\nNo confirmé reproducción.")),
                         "Resultados abiertos. No confirmé reproducción.")

    def test_audio_failure_does_not_synthesize(self):
        from parakeet_agent import ParakeetTranscript
        speaker=Mock(return_value=True)
        session=Conversation(Mock(),Mock())
        run_session(session,Mock(return_value=ParakeetTranscript("CAPTURE_FAILED")),
                    read=Mock(side_effect=["","salir"]),emit=Mock(),speaker=speaker)
        speaker.assert_called_once_with("Hasta luego.")
        session.model.assert_not_called()

    @patch("voice_conversation.run_session",return_value=0)
    @patch("voice_conversation.Resident")
    @patch("piper_agent.speak")
    def test_cli_opt_in(self,speak,resident,run):
        resident.return_value.__enter__.return_value.ready=True
        self.assertEqual(main(["--device","1","--speak"]),0)
        self.assertIs(run.call_args.kwargs["speaker"],speak)
        self.assertEqual(main(["--device","1"]),0)
        self.assertIsNone(run.call_args.kwargs["speaker"])
