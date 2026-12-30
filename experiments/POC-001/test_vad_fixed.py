"""Offline validation of fixed capture and neural VAD metadata boundary."""

import json
import struct
import subprocess
import unittest
from unittest.mock import patch

import stt_agent as stt
from albert import voice_auto_allowed

PCM=struct.pack("<h",500)*(stt.RATE*7)


class VadFixedTests(unittest.TestCase):
    @patch("stt_agent.mic_available",return_value=True)
    @patch("stt_agent.subprocess.run")
    @patch("stt_agent.time.monotonic",side_effect=[0,0,7,7])
    def test_fixed_audio(self,clock,run,mic):
        run.return_value.returncode=0
        run.return_value.stdout=PCM
        status,raw,reason,elapsed=stt.capture_for_vad()
        self.assertEqual(("CAPTURED","FIXED_WINDOW",7000),(status,reason,elapsed))
        self.assertEqual(PCM,raw)
        self.assertIn("RDPSource",run.call_args.args[0])
        self.assertEqual("7",run.call_args.args[0][run.call_args.args[0].index("-t")+1])

    @patch("stt_agent.mic_available",return_value=True)
    @patch("stt_agent.subprocess.run")
    @patch("stt_agent.time.monotonic",side_effect=[0,0,1,1])
    def test_faster_than_wall_capture_rejected(self,clock,run,mic):
        run.return_value.returncode=0
        run.return_value.stdout=PCM
        self.assertEqual("fixed-capture-too-fast",stt.capture_for_vad()[2])

    @patch("stt_agent.mic_available",return_value=True)
    @patch("stt_agent.subprocess.run")
    @patch("stt_agent.time.monotonic",side_effect=[0,0,7,7])
    def test_small_packet_overshoot_trimmed(self,clock,run,mic):
        run.return_value.returncode=0
        run.return_value.stdout=PCM+b"\0"*1024
        self.assertEqual(PCM,stt.capture_for_vad()[1])

    @patch("stt_agent.mic_available",return_value=True)
    @patch("stt_agent.subprocess.run")
    @patch("stt_agent.time.monotonic",side_effect=[0,0,7,7])
    def test_early_short_capture_rejected(self,clock,run,mic):
        run.return_value.returncode=0
        run.return_value.stdout=PCM[:100]
        self.assertEqual("fixed-size-100",stt.capture_for_vad()[2])

    @patch("stt_agent.mic_available",return_value=True)
    @patch("stt_agent.subprocess.run",side_effect=subprocess.TimeoutExpired("ffmpeg",18))
    def test_timeout_reason(self,run,mic):
        self.assertEqual("fixed-timeout",stt.capture_for_vad()[2])

    @patch("stt_agent.subprocess.run")
    def test_vad_end_and_metadata(self,run):
        run.return_value.returncode=0
        run.return_value.stdout=json.dumps({"text":"Albert decime la RAM disponible","speech_ms":2100,"trailing_silence_ms":1400}).encode()
        t=stt.transcribe_vad(PCM)
        self.assertEqual("VAD_SPEECH_END",t.capture_reason)
        self.assertTrue(voice_auto_allowed(t.text,t.capture_reason))
        self.assertIn("--vad-detail",run.call_args.args[0])
        self.assertEqual(PCM,run.call_args.kwargs["input"])

    @patch("stt_agent.subprocess.run")
    def test_last_word_at_edge_requires_confirmation(self,run):
        run.return_value.returncode=0
        run.return_value.stdout=b'{"text":"Albert decime la RAM disponible","speech_ms":2100,"trailing_silence_ms":100}'
        t=stt.transcribe_vad(PCM)
        self.assertEqual("FIXED_POSSIBLY_CUT_OFF",t.capture_reason)
        self.assertFalse(voice_auto_allowed(t.text,t.capture_reason))

    @patch("stt_agent.subprocess.run")
    def test_no_neural_voice(self,run):
        run.return_value.returncode=0
        run.return_value.stdout=b'{"text":"","speech_ms":0,"trailing_silence_ms":7000}'
        self.assertEqual("NO_SPEECH",stt.transcribe_vad(PCM).status)

    @patch("stt_agent.subprocess.run")
    def test_metadata_rejection(self,run):
        run.return_value.returncode=0
        for payload in (b'{"text":"a","speech_ms":7001,"trailing_silence_ms":0}',
                        b'{"text":"a","speech_ms":true,"trailing_silence_ms":0}',
                        b'{"text":"a","speech_ms":5000,"trailing_silence_ms":5000}'):
            run.return_value.stdout=payload
            self.assertEqual("TRANSCRIPTION_FAILED",stt.transcribe_vad(PCM).status)

    def test_signal_statistics(self):
        self.assertEqual((500,500),stt.audio_levels(PCM))

    @patch("stt_agent.capture_for_vad",return_value=("CAPTURED",PCM,"FIXED_WINDOW",7000))
    @patch("stt_agent.transcribe_vad",return_value=stt.Transcript("TRANSCRIBED","hola","VAD_SPEECH_END",speech_ms=1000,trailing_silence_ms=1500))
    def test_listen_reports_neural_metrics(self,model,capture):
        result=stt.listen()
        self.assertEqual(("VAD_SPEECH_END",7000,1000,1500,500),(result.capture_reason,result.audio_ms,result.speech_ms,result.trailing_silence_ms,result.rms))
