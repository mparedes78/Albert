"""Offline public media routing and Windows launcher tests."""
from contextlib import redirect_stdout
import io
import subprocess
import unittest
from unittest.mock import Mock, patch

from albert import CognitiveCore, Intent, Result, interpret, main
import media_agent as media


class MediaTests(unittest.TestCase):
    def test_public_music_intents(self):
        for command in ("Albert, poné música en YouTube",
                        "Albert, poneme música",
                        "Albert, reproducí música en YouTube",
                        "Albert, poné algo de música"):
            with self.subTest(command=command):
                self.assertIs(Intent.PUBLIC_MUSIC, interpret(command))

    def test_personal_playlist_stays_disabled(self):
        self.assertIs(Intent.MEDIA, interpret("Albert, reproducí mi lista Maxi"))
        self.assertEqual("NOT_IMPLEMENTED", CognitiveCore().execute("Albert, reproducí mi lista Maxi").status)

    def test_no_launch_for_ambiguous_or_negated_intents(self):
        mock = Mock()
        core = CognitiveCore({Intent.PUBLIC_MUSIC: mock})
        for command in ("Albert, no pongas música", "Albert, poné música y reiniciá",
                        "Albert, poné música en YouTube y decime la RAM"):
            core.execute(command)
        mock.assert_not_called()

    def test_no_arbitrary_url(self):
        self.assertIs(Intent.UNRECOGNIZED, interpret("Albert, poné música en https://example.org"))

    @patch("media_agent.subprocess.run")
    def test_fixed_launch_success(self, run):
        run.return_value.returncode = 0
        result = media.open_music()
        self.assertEqual("LAUNCH_REQUEST_ACCEPTED", result.status)
        self.assertIn("No puedo confirmar", result.message)
        run.assert_called_once_with(
            [media.POWERSHELL, "-NoProfile", "-NonInteractive", "-Command", media.SCRIPT],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            shell=False, timeout=8, check=False)
        self.assertIn("https://www.youtube.com/watch?v=CFGLoQIhmow", media.SCRIPT)

    @patch("media_agent.subprocess.run")
    def test_failed_launch(self, run):
        run.return_value.returncode = 1
        self.assertEqual("FAILED", media.open_music().status)

    @patch("media_agent.subprocess.run", side_effect=FileNotFoundError())
    def test_missing_launcher(self, run):
        self.assertEqual("UNAVAILABLE", media.open_music().status)

    @patch("media_agent.subprocess.run", side_effect=subprocess.TimeoutExpired("launcher", 8))
    def test_timeout_unverified(self, run):
        self.assertEqual("UNVERIFIED", media.open_music().status)

    @patch("media_agent.open_music", return_value=Result("LAUNCH_REQUEST_ACCEPTED", "fixture"))
    def test_cli_dispatch(self, launch):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(0, main(["Albert, poné música en YouTube"]))
        launch.assert_called_once_with()
        self.assertIn("Abriendo música pública", out.getvalue())

    @patch("media_agent.open_music")
    def test_cli_unknown_no_launch(self, launch):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(2, main(["Albert, hola"]))
        launch.assert_not_called()
