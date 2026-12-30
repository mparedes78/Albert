"""Deterministic timing tests; no actual models, microphone or speaker."""
import base64
from dataclasses import replace
import subprocess
import unittest
from unittest.mock import Mock, patch

import piper_agent as p
from active_conversation import run_active
from conversation_core import Conversation
from voice_evidence import VoiceEvidence
from test_piper_agent import sample_wav
from test_voice_conversation import audio
from test_conversation_r2 import response


class VoiceLatencyTests(unittest.TestCase):
    def test_wav_duration(self):
        self.assertEqual(p.wav_duration_ms(sample_wav()),5)
        self.assertIsNone(p.wav_duration_ms(b"invalid"))

    def test_profiled_native_marker(self):
        raw=sample_wav()
        now=[0]
        def run(*args,**kwargs):
            now[0]=3
            return subprocess.CompletedProcess(args[0],0,b"ALBERT_TIMING_V1 100 2500\r\n")
        with patch("piper_agent.subprocess.run",side_effect=run) as runner:
            result=p.play_profiled(raw,clock=lambda:now[0])
        self.assertEqual(result,p.PlaybackTiming(True,3000,100,2500))
        self.assertEqual(base64.b64decode(runner.call_args.args[0][-1]).decode("utf-16-le"),p.PROFILE_PLAY_SCRIPT)
        self.assertEqual(base64.b64decode(runner.call_args.kwargs["input"]),raw)
        self.assertFalse(runner.call_args.kwargs["shell"])
        self.assertEqual(p.PROFILE_PLAY_SCRIPT.count("$player.PlaySync()"),1)

    def test_native_marker_invalid_or_inconsistent(self):
        for marker in (b"junk",b"ALBERT_TIMING_V1 9999 9999",b"x"*500,b"ALBERT_TIMING_V1 -1 0"):
            with self.subTest(marker=marker),patch("piper_agent.subprocess.run",return_value=subprocess.CompletedProcess([],0,marker)):
                self.assertEqual(p.play_profiled(sample_wav(),clock=lambda:0),p.PlaybackTiming(True,0))

    def test_native_failure(self):
        with patch("piper_agent.subprocess.run",return_value=subprocess.CompletedProcess([],1,b"ALBERT_TIMING_V1 0 0")):
            self.assertEqual(p.play_profiled(sample_wav(),clock=lambda:0),p.PlaybackTiming(False,0))
        with patch("piper_agent.subprocess.run",side_effect=subprocess.TimeoutExpired("player",100)):
            self.assertFalse(p.play_profiled(sample_wav()).ok)

    def test_synthesis_and_playback_independent(self):
        now=[0]
        def synth(_):
            now[0]+=0.3
            return sample_wav()
        def play(_,clock):
            now[0]+=3
            return p.PlaybackTiming(True,3000,100,2500)
        with patch("piper_agent.synthesize",side_effect=synth),patch("piper_agent.play_profiled",side_effect=play):
            result=p.speak_profiled("Hola",clock=lambda:now[0])
        self.assertEqual(result,p.SpeechTiming(True,300,5,300,3000,100,2500))

    def test_synthesis_failure_has_no_playback_data(self):
        with patch("piper_agent.synthesize",return_value=None),patch("piper_agent.play_profiled") as play:
            result=p.speak_profiled("Hola",clock=lambda:0)
        self.assertEqual(result,p.SpeechTiming(False,0))
        play.assert_not_called()

    def test_active_decomposition(self):
        now=[0]
        def speak(_):
            now[0]+=3.3
            return p.SpeechTiming(True,300,2500,300,3000,100,2500)
        def transport(_):
            now[0]+=0.5
            return response({"intent":"hardware.status","parameters":{}})
        heard=replace(audio("Albert, cuánta RAM tenemos"),endpoint_quiet_ms=1100,capture_return_to_transcript_ms=80)
        items=iter([heard,audio("Albert, deja de escuchar.")])
        evidence=VoiceEvidence(True)
        s=Conversation(clock=lambda:now[0])
        with patch("conversation_core.request_local",side_effect=transport):
            result=run_active(s,lambda idle,ready:next(items),speaker=speak,clock=lambda:now[0],
                              evidence=evidence,emit=lambda _:None,metrics=True)
        self.assertEqual(result,0)
        row=evidence.rows[0]
        self.assertEqual(row["speech_ms"],3300)
        self.assertEqual(row["tts_synthesis_ms"],300)
        self.assertEqual(row["playback_wall_ms"],3000)
        self.assertEqual(row["post_capture_to_playback_invocation_ms"],800)
        self.assertEqual(row["post_capture_to_play_sync_call_upper_proxy_ms"],1300)
        self.assertEqual(row["endpoint_quiet_ms"],1100)
        self.assertEqual(row["capture_return_to_transcript_ms"],80)
        self.assertIsNone(row["time_to_first_audio_ms"])

    def test_evidence_numeric_allowlist(self):
        evidence=VoiceEvidence(True)
        evidence.turn("CHAT",audio("private"),1,2,"COMPLETED",3,4,
                      timings={"tts_synthesis_ms":7,"wav_duration_ms":"private","extra":"private"})
        row=evidence.rows[0]
        self.assertEqual(row["tts_synthesis_ms"],7)
        self.assertIsNone(row["wav_duration_ms"])
        self.assertNotIn("extra",row)
        self.assertIsNone(row["time_to_first_audio_ms"])

    def test_legacy_speaker_no_invented_measurements(self):
        items=iter([audio("Albert, cuánta RAM tenemos"),audio("Albert, deja de escuchar.")])
        evidence=VoiceEvidence(True)
        with patch("conversation_core.request_local",return_value=response({"intent":"hardware.status","parameters":{}})):
            run_active(Conversation(),lambda idle,ready:next(items),speaker=Mock(return_value=True),
                       evidence=evidence,emit=lambda _:None)
        row=evidence.rows[0]
        self.assertEqual(row["speech_status"],"COMPLETED")
        self.assertIsNone(row["tts_synthesis_ms"])
        self.assertIsNone(row["post_capture_to_playback_invocation_ms"])
