"""Offline quality-option and public YouTube action tests."""
import io
import struct
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from albert import Intent, Result, main, interpret, voice_auto_allowed
import media_agent as media
import stt_agent as stt

PCM=struct.pack("<h",150)*stt.RATE*7


class QualityTests(unittest.TestCase):
    def test_gain_bounded(self):
        scaled,gain=stt.normalize_pcm(PCM)
        self.assertEqual(len(PCM),len(scaled))
        self.assertEqual(4.0,gain)
        self.assertEqual((600,600),stt.audio_levels(scaled))

    def test_silence_not_amplified(self):
        pcm=b"\0"*stt.RATE*2
        self.assertEqual((pcm,1.0),stt.normalize_pcm(pcm))

    def test_near_clipping_not_increased(self):
        pcm=struct.pack("<h",32000)*stt.RATE
        scaled,gain=stt.normalize_pcm(pcm)
        self.assertLess(gain,1)
        self.assertLessEqual(stt.audio_levels(scaled)[1],30000)

    @patch("stt_agent.subprocess.run")
    def test_model_switch_and_context(self,run):
        run.return_value.returncode=0
        run.return_value.stdout=b'{"text":"Albert","speech_ms":1000,"trailing_silence_ms":2000}'
        self.assertEqual("TRANSCRIBED",stt.transcribe_vad(PCM,"small",True).status)
        self.assertEqual(["--model","small","--context"],run.call_args.args[0][-3:])

    @patch("stt_agent.subprocess.run")
    def test_invalid_model_no_launch(self,run):
        self.assertEqual("TRANSCRIPTION_FAILED",stt.transcribe_vad(PCM,"anything").status)
        run.assert_not_called()

    @patch("stt_agent.subprocess.run")
    def test_punctuation_only_rejected(self,run):
        run.return_value.returncode=0
        run.return_value.stdout=b'{"text":"...","speech_ms":1000,"trailing_silence_ms":2000}'
        self.assertEqual("NO_SPEECH",stt.transcribe_vad(PCM).status)

    def test_youtube_open_is_distinct(self):
        self.assertIs(Intent.MEDIA_OPEN_YOUTUBE,interpret("Hola Albert, abrí el YouTube"))
        self.assertIs(Intent.UNRECOGNIZED,interpret("Albert, no abras YouTube"))
        self.assertFalse(voice_auto_allowed("Albert, abrí YouTube","VAD_SPEECH_END"))

    @patch("media_agent._launch",return_value=Result("LAUNCH_REQUEST_ACCEPTED","fixture"))
    def test_fixed_public_homepage(self,launch):
        self.assertEqual("LAUNCH_REQUEST_ACCEPTED",media.open_youtube().status)
        self.assertIn("'https://www.youtube.com/'",launch.call_args.args[0])

    @patch("media_agent.open_youtube",return_value=Result("LAUNCH_REQUEST_ACCEPTED","fixture"))
    def test_typed_youtube_dispatch(self,launch):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0,main(["Albert, abrí YouTube"]))
        launch.assert_called_once()

    @patch("research_agent.query_exchange_rates")
    @patch("stt_agent.listen",return_value=stt.Transcript("TRANSCRIBED","Albert dame la cotización del dólar","VAD_SPEECH_END"))
    @patch("builtins.input",side_effect=["","n","salir"])
    def test_context_requires_confirmation(self,read,listen,agent):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0,main(["--mic","--interactive","--voice-auto","--stt-context","--stt-model","small"]))
        agent.assert_not_called()
        listen.assert_called_once_with("vad-fixed","wsl",None,"small",False,True)
