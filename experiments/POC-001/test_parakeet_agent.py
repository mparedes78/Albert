"""Offline tests for explicit engine routing, confirmation, and activation."""
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import parakeet_agent as agent
from parakeet_probe import Result as DecodeResult
from albert import main, Result

PCM = b"\xc8\x00" * 16000
ARGS = ["--interactive","--mic","--mic-backend","windows","--mic-device","1","--stt-engine","parakeet"]


class ParakeetAgentTests(unittest.TestCase):
    @patch("parakeet_agent.capture_input",return_value=("CAPTURED",PCM,"FIXED_WINDOW",7800))
    @patch("parakeet_agent.recognize",return_value=DecodeResult("TRANSCRIBED","Albert, abrí YouTube",1700,925000000))
    def test_capture_and_decode(self,decode,capture):
        heard=agent.listen("windows",1)
        capture.assert_called_once_with("vad-fixed","windows",1)
        decode.assert_called_once_with(PCM)
        self.assertEqual(heard.capture_reason,"PARAKEET_FIXED_WINDOW")
        self.assertEqual(heard.worker_peak_rss_bytes,925000000)
        self.assertEqual(heard.audio_ms,1000)

    @patch("parakeet_agent.capture_input",return_value=("CAPTURE_FAILED",None,"failure",100))
    @patch("parakeet_agent.recognize")
    def test_capture_failure(self,decode,capture):
        self.assertEqual(agent.listen().status,"CAPTURE_FAILED")
        decode.assert_not_called()

    @patch("parakeet_agent.listen",return_value=agent.ParakeetTranscript("TRANSCRIBED","Albert, abrí YouTube"))
    @patch("media_agent.open_youtube",return_value=Result("LAUNCH_REQUEST_ACCEPTED","fixture"))
    @patch("builtins.input",side_effect=["","s","salir"])
    def test_confirmed_launch(self,read,launch,listen):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(ARGS),0)
        listen.assert_called_once_with("windows",1,False)
        launch.assert_called_once()

    @patch("parakeet_agent.listen",return_value=agent.ParakeetTranscript("TRANSCRIBED","Albert, dame la cotización del dólar","VAD_SPEECH_END"))
    @patch("research_agent.query_exchange_rates")
    @patch("builtins.input",side_effect=["","n","salir"])
    def test_voice_auto_cannot_bypass_confirmation(self,read,query,listen):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(ARGS+["--voice-auto"]),0)
        query.assert_not_called()
        self.assertIn("Ejecutar",read.call_args_list[1].args[0])

    @patch("parakeet_agent.listen",return_value=agent.ParakeetTranscript("TRANSCRIBED","abrí YouTube"))
    @patch("media_agent.open_youtube")
    @patch("builtins.input",side_effect=["","salir"])
    def test_activation_required(self,read,launch,listen):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(ARGS),0)
        launch.assert_not_called()
        self.assertEqual(read.call_count,2)

    @patch("parakeet_agent.listen",return_value=agent.ParakeetTranscript("NO_SPEECH"))
    @patch("media_agent.open_youtube")
    @patch("builtins.input",side_effect=["","salir"])
    def test_silence_no_confirmation(self,read,launch,listen):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(ARGS),0)
        launch.assert_not_called()
        self.assertEqual(read.call_count,2)

    def test_context_rejected(self):
        with self.assertRaises(SystemExit) as error:
            main(ARGS+["--stt-context"])
        self.assertEqual(error.exception.code,2)
