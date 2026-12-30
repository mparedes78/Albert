"""Offline readiness ordering and startup vs active failure tests."""
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from windows_endpoint_worker import capture, CaptureError
from windows_endpoint_agent import read_event,error_reason,capture_windows_endpoint


class FakeSD:
    class PortAudioError(Exception):
        pass
    def __init__(self,blocks):
        self.blocks=iter(blocks)
        self.default=type("Default",(),{"device":(1,0)})()
    def query_devices(self,index):
        return {"name":"Headset microphone","max_input_channels":1,"default_samplerate":16000}
    def check_input_settings(self,**kwargs):
        pass
    def RawInputStream(self,**kwargs):
        return self
    def __enter__(self):
        return self
    def __exit__(self,*args):
        pass
    def read(self,n):
        level,overflow=next(self.blocks)
        return int(level).to_bytes(2,"little",signed=True)*n,overflow


class ReadyTests(unittest.TestCase):
    @patch("windows_endpoint_worker.time.monotonic",side_effect=range(100))
    def test_warmup_overflow_is_reported_then_ready(self,clock):
        sd=FakeSD([(0,True),(0,False),(0,False)]+[(1000,False)]*2+[(0,False)]*11)
        ready=[]
        header,wav=capture(sd,1,ready.append)
        self.assertEqual(ready,[1])
        self.assertEqual(header["reason"],"SPEECH_END")
        self.assertEqual(header["endpoint_quiet_ms"],1100)
        self.assertTrue(wav.startswith(b"RIFF"))

    def test_unstable_startup_no_ready(self):
        sd=FakeSD([(0,True)]*20)
        ready=[]
        with self.assertRaisesRegex(CaptureError,"startup-unstable"):
            capture(sd,1,ready.append)
        self.assertEqual(ready,[])

    def test_after_ready_overflow_fails(self):
        sd=FakeSD([(0,False),(0,False),(0,True)])
        ready=[]
        with self.assertRaisesRegex(CaptureError,"capture-overflow"):
            capture(sd,1,ready.append)
        self.assertEqual(ready,[0])

    def test_error_allowlist(self):
        self.assertEqual(error_reason({"error":"capture-overflow"}),"native-capture-overflow")
        self.assertEqual(error_reason({"error":"unexpected"}),"native-endpoint-protocol")

    def test_event_does_not_consume_following_record(self):
        import time
        with subprocess.Popen([sys.executable,"-c",'print(\'{"event":"READY","startup_discarded_blocks":0}\',flush=True); print(\'{"error":"capture-overflow"}\',flush=True)'],stdout=subprocess.PIPE,bufsize=0) as proc:
            self.assertEqual(read_event(proc,time.monotonic()+3)["event"],"READY")
            self.assertEqual(json.loads(proc.communicate(timeout=3)[0]),{"error":"capture-overflow"})

    def test_parent_callback_before_capture_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            worker=Path(tmp)/"stub.py"
            worker.write_text('print(\'{"event":"READY","startup_discarded_blocks":1}\',flush=True); print(\'{"error":"capture-overflow"}\',flush=True); raise SystemExit(3)')
            seen=[]
            with patch("windows_endpoint_agent.NATIVE_PYTHON",sys.executable),patch("windows_endpoint_agent.WORKER",str(worker)):
                result=capture_windows_endpoint(on_ready=seen.append)
            self.assertEqual(seen,[1])
            self.assertEqual(result[2],"native-capture-overflow")
