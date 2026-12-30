"""Offline endpoint and session-owned worker protocol checks."""
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import wave
from unittest.mock import patch
from contextlib import redirect_stdout

import windows_endpoint_worker as ep
from windows_endpoint_agent import parse_record
import parakeet_agent
import parakeet_resident
from parakeet_probe import Result
from albert import main

QUIET=struct.pack("<h",0)*320
LOUD=struct.pack("<h",1000)*320
PCM=LOUD*50

class EndpointTests(unittest.TestCase):
    def test_no_speech(self):
        e=ep.Endpoint()
        for _ in range(200):
            e.feed(QUIET)
        self.assertEqual(e.reason,"NO_SPEECH")

    def test_pause(self):
        e=ep.Endpoint()
        for _ in range(10):
            e.feed(LOUD)
        for _ in range(54):
            self.assertIsNone(e.feed(QUIET))
        self.assertEqual(e.feed(QUIET),"SPEECH_END")
        self.assertEqual(e.quiet,55)

    def test_mid_phrase_pause(self):
        e=ep.Endpoint()
        for frame in [LOUD]*10+[QUIET]*30+[LOUD]*5+[QUIET]*55:
            e.feed(frame)
        self.assertEqual(e.reason,"SPEECH_END")
        self.assertEqual(e.count,100)

    def test_duration(self):
        e=ep.Endpoint()
        for _ in range(600):
            e.feed(LOUD)
        self.assertEqual(e.reason,"MAX_DURATION")

    def test_silence_record(self):
        self.assertEqual(parse_record(b'{"reason":"NO_SPEECH","audio_ms":4000,"endpoint_quiet_ms":0}\n'),("NO_SPEECH",4000,0,b""))

    def test_invalid_metadata(self):
        for raw in (b"bad",b'{"reason":"NO_SPEECH","audio_ms":3990,"endpoint_quiet_ms":0}\n',b'{"reason":"NO_SPEECH","audio_ms":4000,"endpoint_quiet_ms":0}\nabc'):
            with self.assertRaises(ValueError):
                parse_record(raw)

    def test_wav_duration(self):
        output=io.BytesIO()
        with wave.open(output,"wb") as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000)
            w.writeframes(LOUD*65)
        raw=b'{"reason":"SPEECH_END","audio_ms":1300,"endpoint_quiet_ms":1100}\n'+output.getvalue()
        self.assertEqual(parse_record(raw)[:3],("SPEECH_END",1300,1100))

    @patch("windows_endpoint_agent.capture_windows_endpoint",return_value=("CAPTURED",PCM,"SPEECH_END",1600,1100))
    def test_adapter(self,capture):
        class Stub:
            def recognize(self,pcm):
                self.pcm=pcm
                return Result("TRANSCRIBED","Albert, hola",300,100)
        stub=Stub()
        result=parakeet_agent.listen("windows",1,False,True,stub)
        self.assertEqual(stub.pcm,PCM)
        self.assertEqual(result.endpoint_quiet_ms,1100)
        self.assertEqual(result.capture_reason,"SPEECH_END")

    @patch("parakeet_agent.listen",return_value=parakeet_agent.ParakeetTranscript("TRANSCRIBED","Albert, abrí YouTube","SPEECH_END",endpoint_quiet_ms=1100))
    @patch("media_agent.open_youtube")
    @patch("builtins.input",side_effect=["","n","salir"])
    def test_adaptive_still_requires_confirmation(self,read,launch,listen):
        args=["--interactive","--mic","--mic-backend","windows","--stt-engine","parakeet","--mic-endpoint","--voice-auto"]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(args),0)
        listen.assert_called_once_with("windows",None,False,True,None)
        launch.assert_not_called()

class ResidentTests(unittest.TestCase):
    def test_reuse_and_cleanup(self):
        source="""import json,sys,struct
print(json.dumps({'ready':True}),flush=True)
i=0
while True:
    h=sys.stdin.buffer.read(4)
    if not h: break
    n=struct.unpack('!I',h)[0]
    data=sys.stdin.buffer.read(n)
    assert len(data)==n
    i+=1
    print(json.dumps({'text': 'Albert '+str(i),'peak_rss_bytes':123}),flush=True)
"""
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"stub.py"
            path.write_text(source)
            with patch.object(parakeet_resident,"PYTHON",sys.executable), patch.object(parakeet_resident,"WORKER",path):
                with parakeet_resident.Resident() as r:
                    self.assertTrue(r.ready)
                    child=r.proc
                    self.assertEqual(r.recognize(PCM).text,"Albert 1")
                    self.assertEqual(r.recognize(PCM).text,"Albert 2")
                    self.assertIs(r.proc,child)
                self.assertIsNotNone(child.poll())
                self.assertFalse(r.ready)

    def test_invalid_handshake(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"stub.py"
            path.write_text('print("{}")')
            with patch.object(parakeet_resident,"PYTHON",sys.executable), patch.object(parakeet_resident,"WORKER",path):
                with parakeet_resident.Resident() as r:
                    self.assertFalse(r.ready)
                    self.assertIsNone(r.proc)
