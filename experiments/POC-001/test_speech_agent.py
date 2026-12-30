"""Offline speech transport and CLI tests. No real audio or Windows access."""
import base64
import io
import subprocess
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from albert import main, Result
import speech_agent as voice


class SpeechTests(unittest.TestCase):
    @patch("speech_agent.subprocess.run")
    def test_fixed_script_and_stdin(self, run):
        run.return_value.returncode = 0
        text = "Consultando el dólar, señor. ' ; $x"
        self.assertTrue(voice.speak(text))
        arg = run.call_args.args[0]
        self.assertEqual(voice.POWERSHELL, arg[0])
        self.assertEqual("-EncodedCommand", arg[-2])
        self.assertEqual(voice.SCRIPT, base64.b64decode(arg[-1]).decode("utf-16-le"))
        self.assertNotIn(text, arg)
        self.assertEqual(text.encode("utf-8"), run.call_args.kwargs["input"])
        self.assertFalse(run.call_args.kwargs["shell"])
        self.assertIn("$synth.Speak($text)", voice.SCRIPT)
        self.assertNotIn("SpeakSsml", voice.SCRIPT)

    @patch("speech_agent.subprocess.run")
    def test_bounds(self, run):
        for text in (None, "", " ", "x"*(voice.MAX_TEXT+1)):
            self.assertFalse(voice.speak(text))
        run.assert_not_called()

    @patch("speech_agent.subprocess.run")
    def test_no_spanish_voice(self, run):
        run.return_value.returncode = 3
        self.assertFalse(voice.speak("Hola"))

    @patch("speech_agent.subprocess.run", side_effect=FileNotFoundError())
    def test_missing_windows(self, run):
        self.assertFalse(voice.speak("Hola"))

    @patch("speech_agent.subprocess.run", side_effect=subprocess.TimeoutExpired("powershell",60))
    def test_timeout(self, run):
        self.assertFalse(voice.speak("Hola"))

    @patch("speech_agent.speak", return_value=True)
    @patch("media_agent.open_music", return_value=Result("LAUNCH_REQUEST_ACCEPTED","fixture"))
    def test_progress_and_result(self, media, speak):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0, main(["--speak", "Albert, poneme música"]))
        self.assertEqual(["Abriendo música pública en YouTube...", "fixture"],
                         [c.args[0] for c in speak.call_args_list])
        media.assert_called_once_with()

    @patch("speech_agent.speak")
    @patch("media_agent.open_music", return_value=Result("LAUNCH_REQUEST_ACCEPTED","fixture"))
    def test_default_silent(self, media, speak):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0, main(["Albert, poneme música"]))
        speak.assert_not_called()

    @patch("speech_agent.speak", return_value=False)
    @patch("media_agent.open_music", return_value=Result("LAUNCH_REQUEST_ACCEPTED","fixture"))
    def test_fallback_does_not_block_agent(self, media, speak):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(0, main(["--speak", "Albert, poneme música"]))
        speak.assert_called_once()
        media.assert_called_once_with()
        self.assertIn("Continúo por texto",output.getvalue())
        self.assertIn("fixture",output.getvalue())

    @patch("speech_agent.speak", return_value=True)
    def test_unknown_still_no_action(self, speak):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(2, main(["--speak","Albert, hola"]))
        self.assertIn("No reconocí", speak.call_args.args[0])
