"""Offline microphone, transcriber and explicit confirmation fixtures."""
from contextlib import redirect_stdout
import io
import struct
import subprocess
import unittest
from unittest.mock import patch

from albert import main, Result
import stt_agent as stt

PCM=struct.pack("<h",500)*stt.RATE


class SttTests(unittest.TestCase):
    @patch("stt_agent.subprocess.run")
    def test_fixed_local_source(self, run):
        run.return_value.returncode=0
        run.return_value.stdout=b"1\tRDPSource\tmodule-rdp-source.c\ts16le"
        self.assertTrue(stt.mic_available())
        args=run.call_args.args[0]
        self.assertEqual([stt.PACTL,"--server="+stt.PULSE,"list","short","sources"],args)
        self.assertEqual(stt.PULSE,run.call_args.kwargs["env"]["PULSE_SERVER"])

    @patch("stt_agent.subprocess.run")
    def test_monitor_not_selected(self, run):
        run.return_value.returncode=0
        run.return_value.stdout=b"1\tRDPSink.monitor\tmodule"
        self.assertFalse(stt.mic_available())

    @patch("stt_agent.subprocess.run")
    @patch("stt_agent.mic_available",return_value=False)
    def test_no_capture_if_source_unavailable(self,mic,run):
        self.assertEqual(("MICROPHONE_UNAVAILABLE",None),stt.capture())
        run.assert_not_called()

    @patch("stt_agent.subprocess.run")
    @patch("stt_agent.mic_available",return_value=True)
    def test_capture_bounded_local(self,mic,run):
        run.return_value.returncode=0
        run.return_value.stdout=PCM
        self.assertEqual(("CAPTURED",PCM),stt.capture())
        argv=run.call_args.args[0]
        self.assertIn("RDPSource",argv)
        self.assertEqual("7",argv[argv.index("-t")+1])
        self.assertEqual("pipe:1",argv[-1])
        self.assertFalse(run.call_args.kwargs["shell"])

    @patch("stt_agent.subprocess.run")
    @patch("stt_agent.mic_available",return_value=True)
    def test_silence(self,mic,run):
        run.return_value.returncode=0
        run.return_value.stdout=b"\0\0"*stt.RATE
        self.assertEqual(("NO_SPEECH",None),stt.capture())

    @patch("stt_agent.subprocess.run",side_effect=subprocess.TimeoutExpired("ffmpeg",15))
    @patch("stt_agent.mic_available",return_value=True)
    def test_capture_timeout(self,mic,run):
        self.assertEqual(("CAPTURE_FAILED",None),stt.capture())

    @patch("stt_agent.subprocess.run")
    def test_transcribe_pipe(self,run):
        run.return_value.returncode=0
        run.return_value.stdout=b'{"text":"Albert, poneme musica"}'
        self.assertEqual(stt.Transcript("TRANSCRIBED","Albert, poneme musica"),stt.transcribe(PCM))
        self.assertEqual(PCM,run.call_args.kwargs["input"])
        self.assertEqual([str(stt.STT_PYTHON),"-B",str(stt.WORKER)],run.call_args.args[0])

    @patch("stt_agent.subprocess.run")
    def test_bad_audio_rejected(self,run):
        self.assertEqual("INVALID_AUDIO",stt.transcribe(b"x").status)
        run.assert_not_called()

    @patch("stt_agent.subprocess.run")
    def test_malformed_transcript(self,run):
        run.return_value.returncode=0
        for value in (b"bad",b'{"text":"hi\\u001b"}',b'{"text":2}',b'{"text":"","extra":0}'):
            run.return_value.stdout=value
            self.assertEqual("TRANSCRIPTION_FAILED",stt.transcribe(PCM).status)

    @patch("stt_agent.subprocess.run",side_effect=FileNotFoundError())
    def test_venv_missing(self,run):
        self.assertEqual("TRANSCRIPTION_FAILED",stt.transcribe(PCM).status)

    @patch("stt_agent.transcribe")
    @patch("stt_agent.capture_for_vad",return_value=("NO_SPEECH",None,"NO_SPEECH",1))
    def test_no_inference_without_audio(self,capture,model):
        self.assertEqual("NO_SPEECH",stt.listen().status)
        model.assert_not_called()

    @patch("media_agent.open_music",return_value=Result("SUCCESS","fixture"))
    @patch("stt_agent.listen",return_value=stt.Transcript("TRANSCRIBED","Albert, poneme musica"))
    @patch("builtins.input",side_effect=["","s","salir"])
    def test_confirmed_voice_command(self,read,hear,agent):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0,main(["--mic","--interactive"]))
        hear.assert_called_once()
        agent.assert_called_once()

    @patch("media_agent.open_music")
    @patch("stt_agent.listen",return_value=stt.Transcript("TRANSCRIBED","Albert, poneme musica"))
    @patch("builtins.input",side_effect=["","n","salir"])
    def test_unconfirmed_voice_never_dispatches(self,read,hear,agent):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0,main(["--mic","--interactive"]))
        agent.assert_not_called()

    @patch("stt_agent.listen")
    @patch("builtins.input",side_effect=["salir"])
    def test_no_capture_without_activation(self,read,hear):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0,main(["--mic","--interactive"]))
        hear.assert_not_called()
