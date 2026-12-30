"""Offline integration verification. Never run real host or device providers."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import timedelta
from types import SimpleNamespace

import run_exp002 as runner
from bounded import bounded_command, GuardStop

import test_adapters as fixture


class IntegrationTests(unittest.TestCase):
    def test_merged_snapshot(self):
        h,g,findings=fixture.gpu_pair()
        snap,reconciled,cap=runner.assemble(
            fixture.windows.normalize(fixture.windows_probes()),
            fixture.linux.normalize(fixture.linux_probes()),h,g,True,
            "integration-fixture",fixture.START,fixture.END)
        self.assertEqual([],runner.validate(snap))
        self.assertEqual("known",cap.status)
        self.assertEqual("consistent",reconciled[0]["capacity_status"])
        self.assertNotIn(fixture.UUID1,json.dumps(snap))

    def test_guards_boundary(self):
        minimum=[runner.MIN_RAM_HOST,runner.MIN_RAM_GUEST,runner.MIN_DISK,
                 runner.MIN_DISK,runner.MIN_DISK,runner.MIN_VRAM]
        self.assertEqual(len(minimum),len(runner.guard_values(*minimum)))
        for i in range(len(minimum)):
            v=minimum.copy()
            v[i]-=1
            with self.subTest(counter=i),self.assertRaises(GuardStop):
                runner.guard_values(*v)

    def test_guard_noninteger(self):
        with self.assertRaises(GuardStop):
            runner.guard_values(True,4,5,6,7,8)

    def test_bounded_command(self):
        self.assertEqual("ok",bounded_command([sys.executable,"-c","print('ok',end='')"]))

    def test_bounded_output(self):
        with self.assertRaises(ValueError):
            bounded_command([sys.executable,"-c","print('x'*10000)"],output_limit=100)

    def test_bounded_timeout(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            bounded_command([sys.executable,"-c","import time;time.sleep(2)"],timeout=0.1)

    def test_bounded_nonzero(self):
        with self.assertRaises(subprocess.CalledProcessError):
            bounded_command([sys.executable,"-c","raise SystemExit(2)"])

    def test_guard_stop_before_spawn(self):
        def stop(): raise GuardStop("fixture-stop")
        with self.assertRaises(GuardStop), patch("bounded.subprocess.Popen") as spawned:
            bounded_command(["not-run"],guard=stop)
            spawned.assert_not_called()

    def test_evidence_tamper(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)
            runner.safe_write(p,"report.json",{"fixture":True})
            runner.seal(p)
            runner.verify(p)
            (p/"report.json").write_text("tampered")
            with self.assertRaises(ValueError):
                runner.verify(p)

    def test_unlisted_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)
            runner.safe_write(p,"report.json",{"fixture":True})
            runner.seal(p)
            (p/"unexpected").write_text("data")
            with self.assertRaises(ValueError):
                runner.verify(p)

    def test_mocked_full_readiness(self):
        win=fixture.windows_probes()
        guest=fixture.linux_probes()
        # Use times inside mocked collection window and adequate fixture reserves.
        guest["memory"]=fixture.probe(fixture.linux.parse_meminfo("MemTotal: 8388608 kB\nMemAvailable: 4194304 kB"))
        hgpu=fixture.probe(fixture.nvidia.parse_csv(fixture.CSV.replace(", 0, 0,",", 2048, 0,")))
        ggpu=hgpu
        def cmd(argv,*a,**kw):
            if argv[0]=="wslpath":
                return "C:\\fixture.ps1"
            return json.dumps({"target_match":True,"registered_matches":1,"wsl_version":2,"backing_drive":"C:",
                               "power_profile":"balanced","powershell_version":"fixture"})
        with tempfile.TemporaryDirectory() as folder, \
                patch.dict(os.environ,{"WSL_DISTRO_NAME":"fixture"}), \
                patch("run_exp002.platform.system",return_value="Linux"), \
                patch("run_exp002.platform.release",return_value="fixture-microsoft"), \
                patch("run_exp002.shutil.which",return_value="fixture"), \
                patch("run_exp002.shutil.disk_usage",return_value=SimpleNamespace(free=20*runner.GIB)), \
                patch("run_exp002.process_tree_rss",return_value=30*runner.MIB), \
                patch("run_exp002.utcnow",side_effect=[fixture.START,fixture.END]), \
                patch("run_exp002.bounded_command",side_effect=cmd), \
                patch("run_exp002.native.command"), \
                patch("run_exp002.native.windows_query",side_effect=lambda query,*a:win[query]), \
                patch("run_exp002.native.nvidia_query",side_effect=lambda exe=None:hgpu if exe else ggpu), \
                patch("run_exp002.native.linux_memory",return_value=guest["memory"]), \
                patch("run_exp002.native.linux_cpu",return_value=guest["cpu"]), \
                patch("run_exp002.native.linux_features",return_value=guest["features"]), \
                patch("run_exp002.native.linux_os",return_value=guest["os"]), \
                patch("run_exp002.native.linux_affinity",return_value=guest["affinity"]), \
                patch("run_exp002.native.linux_cgroup",return_value=guest["cgroup"]), \
                patch("run_exp002.native.linux_storage",return_value=guest["storage"]):
            report,snap=runner.preflight(Path(folder))
            self.assertEqual("READY-FOR-FORMAL-RUNNER-REVIEW",report["status"])
            self.assertEqual("NOT RUN",report["formal_gates"])
            self.assertEqual([],runner.validate(snap))


if __name__=="__main__":
    unittest.main(verbosity=2)
