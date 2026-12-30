"""POC text-routing and hardware summary fixtures; no real providers invoked."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

from albert import CognitiveCore, Intent, Result, interpret
from hardware_agent import summarize


def sample():
    at=datetime(2026,12,22,12,0,tzinfo=timezone.utc)
    def obs(subject,metric,value):
        return {"subject_id":subject,"metric":metric,"value":value,"status":"known",
                "observed_at":(at-timedelta(seconds=1)).isoformat(),
                "valid_until":(at+timedelta(seconds=29)).isoformat()}
    return {"execution_context_id":"guest",
            "entities":[{"kind":"physical_host","id":"host"},
                        {"kind":"execution_context","id":"guest","backing_host_id":"host","backing_status":"resolved"},
                        {"kind":"device","id":"hg","parent_id":"host"},
                        {"kind":"device","id":"gg","parent_id":"guest","backing_device_id":"hg","backing_status":"resolved"}],
            "observations":[obs("host","memory.available_bytes",16*2**30),
                            obs("guest","memory.available_bytes",12*2**30),
                            obs("hg","accelerator.dedicated_memory_free_bytes",5*2**30),
                            obs("gg","accelerator.dedicated_memory_free_bytes",4*2**30)]},at


class IntentTests(unittest.TestCase):
    def test_hardware(self):
        self.assertIs(Intent.HARDWARE,interpret("Albert, decime cuánta memoria y capacidad de GPU tenemos disponible"))
    def test_dollar(self):
        self.assertIs(Intent.EXCHANGE_RATE,interpret("Albert, buscame la cotización del dólar"))
    def test_media(self):
        self.assertIs(Intent.MEDIA,interpret("Albert, reproducí mi lista Maxi"))
    def test_mutating_refused(self):
        self.assertIs(Intent.UNRECOGNIZED,interpret("Albert, libera la memoria disponible"))
    def test_ambiguous_refused(self):
        self.assertIs(Intent.UNRECOGNIZED,interpret("Albert, decime la memoria disponible y la cotización del dólar"))
    def test_unknown_does_not_invoke(self):
        agent=Mock()
        result=CognitiveCore({Intent.HARDWARE:agent}).execute("Albert, hola")
        self.assertEqual("UNRECOGNIZED",result.status);agent.assert_not_called()
    def test_recognized_not_connected(self):
        result=CognitiveCore().execute("Albert, reproducí mi lista Maxi")
        self.assertEqual("NOT_IMPLEMENTED",result.status)
    def test_dispatch(self):
        result=Result("SUCCESS","fixture")
        agent=Mock(return_value=result)
        self.assertEqual(result,CognitiveCore({Intent.HARDWARE:agent}).execute("Albert, decime la RAM disponible"))
        agent.assert_called_once_with()
    def test_agent_error(self):
        agent=Mock(side_effect=RuntimeError("private traceback"))
        result=CognitiveCore({Intent.HARDWARE:agent}).execute("Albert, decime la RAM disponible")
        self.assertEqual("FAILED",result.status);self.assertNotIn("private",result.message)
    def test_cli_disabled_agent(self):
        script=Path(__file__).with_name("albert.py")
        r=subprocess.run([sys.executable,"-B",str(script),"Albert, reproducí mi lista Maxi"],capture_output=True,text=True,timeout=5)
        self.assertEqual(2,r.returncode);self.assertIn("todavía no está conectado",r.stdout)


class HardwareTests(unittest.TestCase):
    def test_no_double_count(self):
        snap,at=sample()
        r=summarize(snap,at)
        self.assertEqual("SUCCESS",r.status)
        self.assertIn("16.00 GiB",r.message);self.assertIn("12.00 GiB",r.message)
        self.assertIn("4.00 GiB",r.message);self.assertNotIn("9.00 GiB",r.message)
    def test_stale_refused(self):
        snap,at=sample()
        self.assertEqual("UNAVAILABLE",summarize(snap,at+timedelta(seconds=29)).status)
    def test_future_refused(self):
        snap,at=sample()
        self.assertEqual("UNAVAILABLE",summarize(snap,at-timedelta(seconds=2)).status)
    def test_unknown_refused(self):
        snap,at=sample();snap["observations"][-1]["status"]="unknown"
        self.assertEqual("UNAVAILABLE",summarize(snap,at).status)
    def test_unresolved_gpu_refused(self):
        snap,at=sample();snap["entities"][-1]["backing_status"]="unresolved"
        self.assertEqual("FAILED",summarize(snap,at).status)
    def test_repeated_backing_refused(self):
        snap,at=sample();extra=deepcopy(snap["entities"][-1]);extra["id"]="duplicate";snap["entities"].append(extra)
        self.assertEqual("FAILED",summarize(snap,at).status)
    def test_ambiguous_source_refused(self):
        snap,at=sample();snap["observations"].append(deepcopy(snap["observations"][-1]))
        self.assertEqual("UNAVAILABLE",summarize(snap,at).status)
