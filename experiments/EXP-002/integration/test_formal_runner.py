"""Formal orchestration tests with injected clocks and fixture-only collectors."""
from copy import deepcopy
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import formal_runner as runner
import formal_review as review
import test_formal_review as review_tests
import test_c22b_capture as capture_tests
import private_provenance as provenance
import run_capture_c22b as capture
from validate_snapshot import utc


class SequenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.clock=review_tests.Clock()
        self.calls=[]
        self.old_umask=os.umask(0o077)
        self.addCleanup(os.umask,self.old_umask)
    def good(self,folder):
        self.calls.append((folder.name,self.clock.now))
        self.clock.wait(4)
        return {"status":runner.PASS}
    def run_sequence(self,collect=None,wait=None,guard=lambda:None):
        return runner.run_sequence(self.root,collect or self.good,self.clock,wait or self.clock.wait,guard)
    def test_three_sequential(self):
        attempts,reason=self.run_sequence()
        self.assertIsNone(reason)
        self.assertEqual([("round-01",0),("round-02",14),("round-03",28)],self.calls)
        self.assertEqual(3,len(attempts))
    def test_stop_no_retry(self):
        def fail(folder):
            self.calls.append(folder.name)
            return {"status":"STOPPED"}
        attempts,reason=self.run_sequence(fail)
        self.assertEqual("round-not-passed-no-retry",reason)
        self.assertEqual(["round-01"],self.calls)
        self.assertEqual("UNVERIFIED",attempts[0]["host_cleanup"])
    def test_guard_stop_before_capture(self):
        def stop():raise runner.GuardStop("fixture")
        attempts,reason=self.run_sequence(guard=stop)
        self.assertEqual([],attempts)
        self.assertEqual("pre-round-guard-stopped",reason)
    def test_interval_failure(self):
        attempts,reason=self.run_sequence(wait=lambda n:self.clock.wait(n-1))
        self.assertEqual(1,len(attempts))
        self.assertEqual("interval-too-short",reason)
    def test_deadline_observed(self):
        def slow(folder):
            self.clock.wait(61)
            return {"status":runner.PASS}
        attempts,reason=self.run_sequence(slow)
        self.assertEqual(1,len(attempts));self.assertEqual("round-deadline",reason)
    def test_interrupt_no_retry(self):
        def interrupt(folder):raise KeyboardInterrupt
        attempts,reason=self.run_sequence(interrupt)
        self.assertEqual("interrupted-no-retry",reason)
        self.assertEqual("UNVERIFIED",attempts[0]["cleanup"])
    def test_interrupted_wait_retains_attempt(self):
        def interrupt(n):raise KeyboardInterrupt
        attempts,reason=self.run_sequence(wait=interrupt)
        self.assertEqual(1,len(attempts));self.assertEqual("interrupted-no-retry",reason)
    def test_tree_seal_and_tamper(self):
        folder=self.root/"round-01";folder.mkdir(mode=0o700)
        runner.c1.safe_write(folder,"report.json",{"fixture":True})
        runner.seal_tree(self.root);runner.verify_tree(self.root)
        (folder/"report.json").write_text("{}")
        with self.assertRaisesRegex(ValueError,"integrity-mismatch"):runner.verify_tree(self.root)
    def test_unlisted_tree_file(self):
        runner.c1.safe_write(self.root,"manifest.json",{"fixture":True})
        runner.seal_tree(self.root)
        runner.c1.safe_write(self.root,"extra.json",{})
        with self.assertRaisesRegex(ValueError,"coverage"):runner.verify_tree(self.root)


class GateTests(unittest.TestCase):
    def test_incomplete_not_run(self):
        gates,result=runner.gate_results([],[],True,0,runner.now())
        self.assertEqual("NOT RUN",gates["EXP002-T01"]["status"])
        self.assertEqual("PASS",gates["EXP002-T05"]["status"])
        self.assertIsNone(result)
    def test_consistent_triplet_not_automatic_acceptance(self):
        snaps=review_tests.snapshot_triplet()
        f=capture_tests.SnapshotTests();f.setUp()
        snap,_=capture.assemble_snapshot(f.result,f.guest,"C:")
        bundle=provenance.build_bundle(f.result,f.guest,snap,"fixture")
        bundles=[deepcopy(bundle) for _ in range(3)]
        for s,b in zip(snaps,bundles):b["snapshot_id"]=s["snapshot_id"]
        gates,result=runner.gate_results(snaps,bundles,True,3,utc(snaps[-1]["collection_finished_at"]))
        self.assertEqual("PASS",gates["EXP002-T03"]["status"])
        self.assertEqual("INCONCLUSIVE",gates["EXP002-T06"]["status"])
        self.assertEqual("INCONCLUSIVE",gates["EXP002-T07"]["status"])
        self.assertEqual("CONSISTENT",result["private_gpu_identity"])
    def test_cli_review_only(self):
        result=subprocess.run([sys.executable,"-B",str(Path(runner.__file__)),"--review-only"],
                              capture_output=True,text=True,timeout=10)
        self.assertEqual(0,result.returncode);self.assertIn("READY-FOR-OWNER-REVIEW",result.stdout)
    def test_cli_denies_execution_without_authorization(self):
        result=subprocess.run([sys.executable,"-B",str(Path(runner.__file__)),"--execute"],
                              capture_output=True,text=True,timeout=10)
        self.assertNotEqual(0,result.returncode);self.assertIn("authorization",result.stderr)

class CleanupEvidenceTests(unittest.TestCase):
    def report(self):
        seq=runner.collector.HOST_SEQUENCE[:2]+["nvidia-version"]+runner.collector.HOST_SEQUENCE[2:]
        return {"status":"STOPPED","host_status":"PASS","host_provider_reports":[
            {"provider":name,"status":"PASS","cleanup_status":"verified-empty",
             "natural_job_empty":True,"exit_code":0} for name in seq]}
    def test_cleanup_preserved_on_later_guard_stop(self):
        self.assertEqual("verified-empty",runner.host_cleanup_status(self.report()))
    def test_partial_cleanup_unverified(self):
        report=self.report();report["host_provider_reports"].pop()
        self.assertEqual("UNVERIFIED",runner.host_cleanup_status(report))
