"""Offline endpoint, real synthetic pipe lifecycle and read-only voice policy."""
from contextlib import redirect_stdout
import io
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch

from albert import Result, main, voice_auto_allowed
import stt_agent as stt
from voice_endpoint import Endpoint, FRAME_BYTES, WAIT_FRAMES, MAX_FRAMES

QUIET=b"\0"*FRAME_BYTES
LOUD=struct.pack("<h",800)*(FRAME_BYTES//2)


def feed_frames(endpoint, frame, count):
    for _ in range(count):
        if endpoint.feed(frame):
            break
    return endpoint.reason


class EndpointTests(unittest.TestCase):
    def test_silence_ends_capture(self):
        detector=Endpoint()
        self.assertEqual("NO_SPEECH",feed_frames(detector,QUIET,WAIT_FRAMES))
        self.assertEqual(b"",detector.pcm())

    def test_speech_then_silence(self):
        detector=Endpoint()
        feed_frames(detector,QUIET,10)
        feed_frames(detector,LOUD,30)
        self.assertEqual("SPEECH_END",feed_frames(detector,QUIET,55))
        self.assertLess(len(detector.pcm()),stt.MAX_PCM)
        self.assertTrue(detector.started)

    def test_short_pause_does_not_end_turn(self):
        detector=Endpoint()
        feed_frames(detector,LOUD,30)
        self.assertIsNone(feed_frames(detector,QUIET,30))
        self.assertIsNone(feed_frames(detector,LOUD,10))
        self.assertEqual("SPEECH_END",feed_frames(detector,QUIET,55))

    def test_max_duration(self):
        detector=Endpoint()
        self.assertEqual("MAX_DURATION",feed_frames(detector,LOUD,MAX_FRAMES))
        self.assertEqual(stt.MAX_PCM,len(detector.pcm()))

    def test_split_frame(self):
        detector=Endpoint()
        detector.feed(LOUD[:13])
        detector.feed(LOUD[13:])
        feed_frames(detector,LOUD,2)
        self.assertTrue(detector.started)

    def test_oversize_chunk_rejected(self):
        with self.assertRaises(ValueError):
            Endpoint().feed(b"x"*8193)

    @patch("stt_agent.mic_available",return_value=False)
    @patch("stt_agent.subprocess.Popen")
    def test_missing_microphone_no_spawn(self,spawn,mic):
        self.assertEqual("MICROPHONE_UNAVAILABLE",stt.capture_adaptive()[0])
        spawn.assert_not_called()

    @patch("stt_agent.mic_available",return_value=True)
    def test_synthetic_pipe_cleanup(self,mic):
        real_popen=subprocess.Popen
        children=[]
        def fake_popen(args,**kwargs):
            self.assertIn("RDPSource",args)
            self.assertFalse(kwargs["shell"])
            script=("import sys,time; "
                    "sys.stdout.buffer.write(b'\\x20\\x03'*9600+b'\\0'*40000); "
                    "sys.stdout.buffer.flush(); time.sleep(8)")
            child=real_popen([sys.executable,"-c",script],**kwargs)
            children.append(child)
            return child
        with patch("stt_agent.subprocess.Popen",side_effect=fake_popen):
            status,pcm,reason,elapsed=stt.capture_adaptive()
        self.assertEqual("CAPTURED",status)
        self.assertEqual("SPEECH_END",reason)
        self.assertGreaterEqual(len(pcm),stt.RATE*2)
        self.assertIsNotNone(children[0].poll())
        self.assertTrue(children[0].stdout.closed)

    @patch("stt_agent.mic_available",return_value=True)
    def test_early_eof_diagnosed(self,mic):
        real_popen=subprocess.Popen
        def fake_popen(args,**kwargs):
            return real_popen([sys.executable,"-c","import sys; sys.exit(1)"],**kwargs)
        with patch("stt_agent.subprocess.Popen",side_effect=fake_popen):
            status,pcm,reason,elapsed=stt.capture_adaptive()
        self.assertEqual("CAPTURE_FAILED",status)
        self.assertEqual("early-eof-1",reason)
        self.assertIsNone(pcm)

    def test_read_only_policy(self):
        self.assertTrue(voice_auto_allowed("Albert, buscame cotización del dólar","SPEECH_END"))
        self.assertTrue(voice_auto_allowed("Albert, decime la RAM disponible","SPEECH_END"))
        for text,reason in (
            ("buscame cotización del dólar","SPEECH_END"),
            ("Albert, buscame cotización del dólar","MAX_DURATION"),
            ("Albert, poneme música","SPEECH_END"),
            ("Albert, no consultame dólar","SPEECH_END"),
            ("Albert, comprame dólar, decime precio","SPEECH_END")):
            self.assertFalse(voice_auto_allowed(text,reason))

    @patch("research_agent.query_exchange_rates",return_value=Result("SUCCESS","fixture"))
    @patch("stt_agent.listen",return_value=stt.Transcript("TRANSCRIBED","Albert, buscame cotización del dólar","SPEECH_END",100,90,10))
    @patch("builtins.input",side_effect=["","salir"])
    def test_auto_readonly_without_confirmation(self,read,hear,agent):
        output=io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(0,main(["--mic","--interactive","--voice-auto","--metrics"]))
        agent.assert_called_once()
        self.assertIn("solo lectura autorizada",output.getvalue())
        self.assertIn("capture_ms=100",output.getvalue())
        self.assertIn("exchange_rate_ms=",output.getvalue())

    @patch("media_agent.open_music")
    @patch("stt_agent.listen",return_value=stt.Transcript("TRANSCRIBED","Albert, poneme musica","SPEECH_END"))
    @patch("builtins.input",side_effect=["","n","salir"])
    def test_auto_mode_media_still_confirmation(self,read,hear,agent):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0,main(["--mic","--interactive","--voice-auto"]))
        agent.assert_not_called()

    @patch("research_agent.query_exchange_rates")
    @patch("stt_agent.listen",return_value=stt.Transcript("TRANSCRIBED","Albert, cotización del dólar","MAX_DURATION"))
    @patch("builtins.input",side_effect=["","n","salir"])
    def test_cutoff_still_confirmation(self,read,hear,agent):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0,main(["--mic","--interactive","--voice-auto"]))
        agent.assert_not_called()
