"""Offline replay and model response validation."""
import json
import struct
import unittest
from unittest.mock import patch
from parakeet_probe import Result
from utterance_probe import acoustic_candidates, lexical_incomplete, semantic_decision, evaluate

LOUD=struct.pack("<h",1000)*320
QUIET=bytes(640)

class EndpointTests(unittest.TestCase):
    def test_short_pause(self):
        self.assertEqual(acoustic_candidates(LOUD*50+QUIET*30+LOUD*50),[])

    def test_two_pauses(self):
        pcm=LOUD*50+QUIET*60+LOUD*50+QUIET*120
        self.assertEqual([c.end_ms for c in acoustic_candidates(pcm)],[2100,4300,5600])

    def test_silence(self):
        self.assertEqual(acoustic_candidates(QUIET*350),[])

    def test_incomplete(self):
        for text in ["Albert","Albert, buscame","Albert, necesito que me digas","Albert, música de"]:
            self.assertTrue(lexical_incomplete(text))
        self.assertFalse(lexical_incomplete("Albert, abrí YouTube"))

    @patch("utterance_probe.request_local")
    def test_lexical_veto(self,call):
        self.assertEqual(semantic_decision("Albert, buscame"),"INCOMPLETE")
        call.assert_not_called()

    @patch("utterance_probe.request_local")
    def test_semantic_valid(self,call):
        call.return_value=json.dumps({"done":True,"message":{"role":"assistant","content":'{"decision":"COMPLETE"}'}}).encode()
        self.assertEqual(semantic_decision("Albert, dame la cotización del dólar"),"COMPLETE")

    @patch("utterance_probe.request_local")
    def test_semantic_invalid(self,call):
        for content in ['{}','{"decision":"COMPLETE","action":"open"}','{"decision":"something"}']:
            call.return_value=json.dumps({"done":True,"message":{"role":"assistant","content":content}}).encode()
            self.assertEqual(semantic_decision("Albert, abrí YouTube"),"UNCERTAIN")

    @patch("utterance_probe.request_local",side_effect=TimeoutError())
    def test_unavailable(self,call):
        self.assertEqual(semantic_decision("Albert, abrí YouTube"),"UNCERTAIN")

    def test_replay_uses_identical_prefix(self):
        pcm=LOUD*50+QUIET*60+LOUD*50+QUIET*120
        captured=[]
        def recognize(prefix):
            captured.append(prefix)
            return Result("TRANSCRIBED","Albert, buscame" if len(captured)==1 else "Albert, buscame música de Queen",100,1)
        out=evaluate(pcm,recognize,lambda s:"INCOMPLETE" if lexical_incomplete(s) else "COMPLETE")
        self.assertEqual(out["acoustic_end_ms"],2100)
        self.assertEqual(out["semantic_end_ms"],4300)
        self.assertEqual(captured[1],pcm[:4300*32])

    def test_no_semantic_endpoint_if_uncertain(self):
        pcm=LOUD*50+QUIET*120
        out=evaluate(pcm,lambda _:Result("TRANSCRIBED","Albert, hola",100),lambda _:"UNCERTAIN")
        self.assertIsNone(out["semantic_end_ms"])
