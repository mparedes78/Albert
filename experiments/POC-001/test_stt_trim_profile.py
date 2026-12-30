"""Regression coverage for candidate signal processing and CLI wiring."""
import struct
import unittest
from unittest.mock import Mock, patch

from parakeet_agent import listen
from parakeet_probe import Result
from stt_trim_profile import trim_pcm
from voice_conversation import main


def clip(pre_ms, speech_ms, post_ms):
    return (b"\0\0" * (pre_ms * 16) +
            struct.pack("<h", 2000) * (speech_ms * 16) +
            b"\0\0" * (post_ms * 16))


class TrimTests(unittest.TestCase):
    def test_fixed_margins(self):
        self.assertEqual(trim_pcm(clip(2000, 1000, 4000)), clip(600, 1000, 1100))

    def test_adaptive_margins(self):
        self.assertEqual(trim_pcm(clip(900, 800, 1100)), clip(600, 800, 1100))

    def test_partial_frame_and_no_gain(self):
        raw = clip(1000, 20, 1111)
        out = trim_pcm(raw)
        self.assertEqual(out, clip(600, 20, 1100))

    def test_silence_unchanged(self):
        self.assertEqual(trim_pcm(bytes(224000)), bytes(224000))

    def test_short_invalid_unchanged(self):
        self.assertEqual(trim_pcm(b"\0\0"), b"\0\0")

    def test_runtime_minimum_preserved(self):
        raw = clip(0, 20, 1000)
        self.assertGreaterEqual(len(trim_pcm(raw)), 32000)

    def test_resident_receives_candidate_and_metrics_preserve_capture(self):
        raw = clip(2000, 1000, 4000)
        resident = Mock()
        resident.recognize.return_value = Result("TRANSCRIBED", "Albert", 75, 1000)
        with patch("parakeet_agent.capture_input", return_value=("CAPTURED", raw, "FIXED_WINDOW", 7600)):
            result = listen(resident=resident, trim_audio=True)
        resident.recognize.assert_called_once_with(clip(600, 1000, 1100))
        self.assertEqual((result.audio_ms, result.stt_input_ms, result.transcription_ms), (7000, 2700, 75))
        self.assertEqual(result.stt_profile, "trim_600_1100")

    def test_baseline_unchanged(self):
        raw = clip(2000, 1000, 4000)
        resident = Mock()
        resident.recognize.return_value = Result("TRANSCRIBED", "Albert", 75, 1000)
        with patch("parakeet_agent.capture_input", return_value=("CAPTURED", raw, "FIXED_WINDOW", 7600)):
            result = listen(resident=resident)
        resident.recognize.assert_called_once_with(raw)
        self.assertEqual((result.audio_ms, result.stt_input_ms), (7000, 7000))

    def test_adaptive_incomplete_not_trimmed(self):
        raw = clip(2000, 1000, 9000)
        resident = Mock()
        resident.recognize.return_value = Result("TRANSCRIBED", "Albert", 75, 1000)
        with patch("windows_endpoint_agent.capture_windows_endpoint", return_value=("CAPTURED", raw, "MAX_DURATION", 12500, 0)):
            result = listen(resident=resident, adaptive=True, trim_audio=True)
        resident.recognize.assert_called_once_with(raw)
        self.assertEqual(result.stt_profile, "baseline")

    def test_error_does_not_decode(self):
        resident = Mock()
        with patch("parakeet_agent.capture_input", return_value=("CAPTURE_FAILED", None, "error", 15)):
            result = listen(resident=resident, trim_audio=True)
        resident.recognize.assert_not_called()
        self.assertEqual(result.status, "CAPTURE_FAILED")

    def test_trim_cannot_enable_voice_confirmation(self):
        with self.assertRaises(SystemExit) as error:
            main(["--stt-trim", "--voice-confirm"])
        self.assertEqual(error.exception.code, 2)

    @patch("voice_conversation.listen")
    @patch("voice_conversation.Resident")
    @patch("voice_conversation.run_session")
    def test_cli_routes_opt_in(self, run, resident, listener):
        resident.return_value.__enter__.return_value.ready = True
        run.side_effect = lambda session, capture, **kwargs: capture()
        main(["--stt-trim", "--device", "1"])
        self.assertTrue(listener.call_args.kwargs["trim_audio"])
        self.assertFalse(run.call_args.kwargs["voice_confirm"])
