"""Offline tests for the diagnostic adapter, no model or microphone required."""
import json
import subprocess
import unittest
from unittest.mock import patch
from parakeet_probe import recognize, PYTHON, WORKER


PCM = b"\xc8\x00" * 16000


class ParakeetProbeTests(unittest.TestCase):
    def response(self, data, code=0):
        return subprocess.CompletedProcess([], code, json.dumps(data).encode(), b"")

    @patch("parakeet_probe.subprocess.run")
    def test_success(self, run):
        run.return_value = self.response({"text":"Albert, abrí YouTube","peak_rss_bytes":100})
        result = recognize(PCM)
        self.assertEqual(result.status,"TRANSCRIBED")
        self.assertEqual(result.text,"Albert, abrí YouTube")
        self.assertEqual(result.peak_rss_bytes,100)
        self.assertEqual(run.call_args.args[0],[str(PYTHON),"-B",str(WORKER)])
        self.assertEqual(run.call_args.kwargs["input"],PCM)
        self.assertFalse(run.call_args.kwargs["shell"])

    @patch("parakeet_probe.subprocess.run")
    def test_silence(self, run):
        self.assertEqual(recognize(bytes(len(PCM))).status,"NO_SPEECH")
        run.assert_not_called()

    @patch("parakeet_probe.subprocess.run")
    def test_invalid_input(self, run):
        self.assertEqual(recognize(b"abc").status,"INVALID_AUDIO")
        run.assert_not_called()

    @patch("parakeet_probe.subprocess.run")
    def test_missing(self, run):
        run.return_value = self.response({},3)
        self.assertEqual(recognize(PCM).status,"MODEL_MISSING")

    @patch("parakeet_probe.subprocess.run")
    def test_timeout(self, run):
        run.side_effect = subprocess.TimeoutExpired("worker",45)
        self.assertEqual(recognize(PCM).status,"TRANSCRIPTION_FAILED")

    @patch("parakeet_probe.subprocess.run")
    def test_invalid_record(self, run):
        for data in ([],{"text":"Hi","peak_rss_bytes":True},{"text":"a"*513,"peak_rss_bytes":1},{"text":"Hi\nthere","peak_rss_bytes":1}):
            run.return_value = self.response(data)
            self.assertEqual(recognize(PCM).status,"TRANSCRIPTION_FAILED")

    @patch("parakeet_probe.subprocess.run")
    def test_empty_or_punctuation(self, run):
        for text in ("", "..."):
            run.return_value = self.response({"text":text,"peak_rss_bytes":100})
            self.assertEqual(recognize(PCM).status,"NO_SPEECH")
