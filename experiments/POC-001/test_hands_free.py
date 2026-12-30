"""Hands-free policy, bounded audio, and private-pipe tests without hardware."""
import io
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout

from windows_endpoint_worker import ContinuousEndpoint, IDLE_FRAMES
from windows_endpoint_agent import parse_record,capture_windows_endpoint
from parakeet_agent import ParakeetTranscript
from albert import main, Result

QUIET=bytes(640)
LOUD=struct.pack("<h",1000)*320
ARGS=["--interactive","--mic","--mic-backend","windows","--stt-engine","parakeet","--stt-resident","--mic-endpoint","--hands-free"]


class ContinuousTests(unittest.TestCase):
    def test_idle_buffer_bounded(self):
        e=ContinuousEndpoint()
        for _ in range(IDLE_FRAMES):
            e.feed(QUIET)
            self.assertLessEqual(len(e.pre),25)
        self.assertEqual(e.reason,"IDLE_TIMEOUT")
        self.assertFalse(e.pcm)
        self.assertEqual(e.count,0)

    def test_can_speak_after_old_four_second_timeout(self):
        e=ContinuousEndpoint()
        for _ in range(400):
            e.feed(QUIET)
        for _ in range(5):
            e.feed(LOUD)
        for _ in range(55):
            e.feed(QUIET)
        self.assertEqual(e.reason,"SPEECH_END")
        self.assertEqual(len(e.pcm),82*640)

    def test_max_utterance(self):
        e=ContinuousEndpoint()
        for _ in range(700):
            e.feed(LOUD)
        self.assertEqual(e.reason,"MAX_DURATION")
        self.assertEqual(len(e.pcm),600*640)

    def test_idle_record(self):
        self.assertEqual(parse_record(b'{"reason":"IDLE_TIMEOUT","audio_ms":0,"endpoint_quiet_ms":0}\n'),("IDLE_TIMEOUT",0,0,b""))

    def test_transport_continuous(self):
        with tempfile.TemporaryDirectory() as tmp:
            worker=Path(tmp)/"stub.py"
            worker.write_text('import sys; assert "--continuous" in sys.argv; print(\'{"event":"READY","startup_discarded_blocks":0}\',flush=True); print(\'{"reason":"IDLE_TIMEOUT","audio_ms":0,"endpoint_quiet_ms":0}\',flush=True)')
            seen=[]
            with patch("windows_endpoint_agent.NATIVE_PYTHON",sys.executable),patch("windows_endpoint_agent.WORKER",str(worker)):
                response=capture_windows_endpoint(continuous=True,on_ready=seen.append)
            self.assertEqual(response[0],"IDLE_TIMEOUT")
            self.assertEqual(seen,[0])

    @patch("windows_endpoint_agent.capture_windows_endpoint",return_value=("CAPTURED",LOUD*600,"MAX_DURATION",12000,0))
    @patch("parakeet_agent.recognize")
    def test_truncated_utterance_not_decoded(self,recognize,capture):
        from parakeet_agent import listen
        result=listen(adaptive=True,continuous=True)
        self.assertEqual(result.status,"INCOMPLETE_UTTERANCE")
        recognize.assert_not_called()


class HandsFreeTests(unittest.TestCase):
    def run_session(self,heard,inputs,extra=()):
        screen=io.StringIO()
        with patch("parakeet_resident.Resident") as resident, patch("parakeet_agent.listen",side_effect=heard) as listen, patch("media_agent.open_youtube",return_value=Result("LAUNCH_REQUEST_ACCEPTED","fixture")) as launch, patch("builtins.input",side_effect=inputs) as read, redirect_stdout(screen):
            resident.return_value.__enter__.return_value.ready=True
            result=main(ARGS+list(extra))
            return result,listen.call_count,launch.call_count,read.call_count,screen.getvalue()

    def test_no_activation_discarded_then_confirmed(self):
        heard=[ParakeetTranscript("TRANSCRIBED","private background words","SPEECH_END"),ParakeetTranscript("TRANSCRIBED","Albert, abrí YouTube","SPEECH_END"),ParakeetTranscript("IDLE_TIMEOUT")]
        result,captures,launches,reads,screen=self.run_session(heard,["s","salir"])
        self.assertEqual((result,captures,launches,reads),(0,3,1,2))
        self.assertNotIn("private background words",screen)
        self.assertIn("Micrófono pausado para confirmación",screen)

    def test_cancellation_and_idle(self):
        heard=[ParakeetTranscript("TRANSCRIBED","Albert, abrí YouTube","SPEECH_END"),ParakeetTranscript("IDLE_TIMEOUT")]
        result,captures,launches,reads,screen=self.run_session(heard,["n","salir"],["--voice-auto"])
        self.assertEqual((result,captures,launches,reads),(0,2,0,2))

    def test_voice_pause(self):
        heard=[ParakeetTranscript("TRANSCRIBED","Albert, deja de escuchar","SPEECH_END")]
        result,captures,launches,reads,screen=self.run_session(heard,["salir"])
        self.assertEqual((result,captures,launches,reads),(0,1,0,1))
        self.assertIn("Micrófono pausado",screen)

    def test_transport_failure_pauses(self):
        heard=[ParakeetTranscript("CAPTURE_FAILED")]
        result,captures,launches,reads,screen=self.run_session(heard,["salir"])
        self.assertEqual((result,captures,launches,reads),(0,1,0,1))
        self.assertIn("Escucha pausada por error",screen)
