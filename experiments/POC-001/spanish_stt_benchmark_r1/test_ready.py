import io
import json
import subprocess
import sys
import unittest
import wave
from unittest.mock import patch
from types import SimpleNamespace

from native_benchmark_mic import capture
from resident import Resident

class ReadyTests(unittest.TestCase):
    def test_ready_after_two_good_blocks_before_recording(self):
        events=[]
        class Stream:
            def __enter__(self): events.append("open"); return self
            def __exit__(self,*args): events.append("close")
            def read(self,count):
                events.append("read")
                return b"\0"*(count*2),False
        sd=SimpleNamespace(query_devices=lambda _:{"name":"Headset","max_input_channels":1,"default_samplerate":16000},
                           check_input_settings=lambda **_:None,RawInputStream=lambda **_:Stream())
        raw=capture(sd,1,lambda:events.append("ready"))
        self.assertEqual(events[:5],["open","read","read","ready","read"])
        self.assertEqual(events[-1],"close")
        with wave.open(io.BytesIO(raw)) as w:
            self.assertEqual(w.getnframes(),112000)

    def test_no_ready_on_unstable_start(self):
        class Stream:
            def __enter__(self): return self
            def __exit__(self,*args): pass
            def read(self,count): return b"",True
        sd=SimpleNamespace(query_devices=lambda _:{"name":"Headset","max_input_channels":1,"default_samplerate":16000},
                           check_input_settings=lambda **_:None,RawInputStream=lambda **_:Stream())
        flags=[]
        with self.assertRaises(ValueError):
            capture(sd,1,lambda:flags.append(True))
        self.assertEqual(flags,[])

    def test_resident_json_roundtrip(self):
        r=Resident("fixture")
        r.proc=subprocess.Popen([sys.executable,"-u","-c",
            'import sys,json; print(json.dumps({"event":"READY"})); d=json.loads(sys.stdin.readline()); print(json.dumps({"event":"TRANSCRIPT","case_id":d["case_id"]}))'],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,bufsize=0)
        try:
            self.assertEqual(r.receive("READY",3)["event"],"READY")
            self.assertEqual(r.send({"case_id":5},"TRANSCRIPT")["case_id"],5)
        finally:
            r.close()

if __name__=="__main__":
    unittest.main()
