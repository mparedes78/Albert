"""No local models, downloads, real audio, or native Windows processes."""
import base64
import io
import subprocess
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
import wave

import piper_agent as p
import piper_worker as worker
from albert import main, Result


def sample_wav(channels=1):
    output=io.BytesIO()
    with wave.open(output,"wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(22050)
        w.writeframes(b"\0\0"*100*channels)
    return output.getvalue()


class PiperTests(unittest.TestCase):
    def test_wav_validation(self):
        self.assertTrue(p.valid_wav(sample_wav()))
        self.assertFalse(p.valid_wav(b"not-wav"))
        self.assertFalse(p.valid_wav(sample_wav(2)))
        self.assertFalse(p.valid_wav(sample_wav()[:-10]))

    def test_write_bound(self):
        with self.assertRaises(ValueError):
            worker.BoundedBuffer().write(b"x"*(worker.MAX_WAV+1))

    @patch("piper_agent.subprocess.run")
    def test_fixed_worker_stdin(self, run):
        run.return_value.returncode=0
        run.return_value.stdout=sample_wav()
        self.assertEqual(sample_wav(),p.synthesize("Hola Max"))
        self.assertEqual([str(p.PYTHON),"-B",str(p.WORKER)],run.call_args.args[0])
        self.assertEqual(b"Hola Max",run.call_args.kwargs["input"])
        self.assertFalse(run.call_args.kwargs["shell"])

    @patch("piper_agent.subprocess.run")
    def test_no_invalid_text(self, run):
        for text in ("", "x"*1201, None):
            self.assertIsNone(p.synthesize(text))
        run.assert_not_called()

    @patch("piper_agent.subprocess.run", side_effect=FileNotFoundError())
    def test_missing_venv(self, run):
        self.assertIsNone(p.synthesize("Hola"))

    @patch("piper_agent.subprocess.run", side_effect=subprocess.TimeoutExpired("piper",60))
    def test_synth_timeout(self, run):
        self.assertIsNone(p.synthesize("Hola"))

    @patch("piper_agent.subprocess.run")
    def test_invalid_output(self, run):
        run.return_value.returncode=0
        run.return_value.stdout=b"bad"
        self.assertIsNone(p.synthesize("Hola"))

    @patch("piper_agent.subprocess.run")
    def test_playback_fixed_script(self, run):
        run.return_value.returncode=0
        raw=sample_wav()
        self.assertTrue(p.play(raw))
        argv=run.call_args.args[0]
        self.assertEqual(p.POWERSHELL,argv[0])
        self.assertEqual(p.PLAY_SCRIPT,base64.b64decode(argv[-1]).decode("utf-16-le"))
        self.assertEqual(raw,base64.b64decode(run.call_args.kwargs["input"]))
        self.assertFalse(run.call_args.kwargs["shell"])

    @patch("piper_agent.subprocess.run")
    def test_bad_audio_no_play(self, run):
        self.assertFalse(p.play(b"bad"))
        run.assert_not_called()

    @patch("piper_agent.play")
    @patch("piper_agent.synthesize",return_value=None)
    def test_synthesis_failure_no_play(self,synth,play):
        self.assertFalse(p.speak("Hola"))
        play.assert_not_called()

    @patch("piper_agent.speak",return_value=True)
    @patch("media_agent.open_music",return_value=Result("LAUNCH_REQUEST_ACCEPTED","fixture"))
    def test_opt_in_piper(self,agent,speak):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0,main(["--speak","--voice","piper","Albert, poneme música"]))
        self.assertEqual(2,speak.call_count)
        agent.assert_called_once()

    @patch("piper_agent.speak",return_value=False)
    @patch("media_agent.open_music",return_value=Result("LAUNCH_REQUEST_ACCEPTED","fixture"))
    def test_text_fallback(self,agent,speak):
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(0,main(["--speak","--voice","piper","Albert, poneme música"]))
        self.assertIn("Continúo por texto",out.getvalue())
        speak.assert_called_once()
