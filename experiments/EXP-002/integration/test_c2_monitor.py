"""Offline C2.1 tests; no Windows provider, GPU, or formal run."""
import ctypes as C
import os
import tempfile
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

from bounded import bounded_command
from c2_monitor import GIB, MIB, ProbeStop, require_sample, run_probe
from windows_job_monitor import (WindowsJob, ProcessInfo, CREATE_SUSPENDED, CREATE_NO_WINDOW,
    EXTENDED_STARTUPINFO_PRESENT, PROC_THREAD_ATTRIBUTE_JOB_LIST, SIZE, BOOL,
    BasicLimit, ExtendedLimit, JobPids, MemoryStatus, ProcessMemory, StartupInfo, StartupInfoEx, seal_probe)


class Clock:
    def __init__(self): self.now = 0.0
    def __call__(self): return self.now
    def sleep(self, seconds): self.now += seconds


class FakeJob:
    def __init__(self, clock):
        self.clock = clock
        self.active = 0
        self.rss = 50*MIB
        self.ram = 8*GIB
        self.disk = 20*GIB
        self.gap = 0.01
        self.cleanup_calls = 0
        self.cleanup_ok = True
        self.launch_count = 2
        self.launch_failure = False

    def sample(self):
        self.clock.sleep(self.gap)
        return {'available_ram_bytes':self.ram,'free_disk_bytes':self.disk,
                'tree_rss_bytes':self.rss,'active_job_processes':self.active}

    def launch(self):
        self.active = self.launch_count
        if self.launch_failure:
            raise OSError('private fixture message')

    def cleanup(self):
        self.cleanup_calls += 1
        if self.cleanup_ok:
            self.active = 0
        return self.cleanup_ok


class MonitorTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.job = FakeJob(self.clock)

    def run_fixture(self):
        return run_probe(self.job,self.clock,self.clock.sleep)

    def test_success(self):
        report = self.run_fixture()
        self.assertEqual('MONITOR-PROBE-PASS',report['status'])
        self.assertEqual('verified-empty',report['cleanup_status'])
        self.assertEqual('NOT RUN',report['formal_gates'])
        self.assertEqual(2,report['maximum_owned_job_processes'])
        self.assertLessEqual(report['max_active_sample_gap_ms'],1000)
        self.assertEqual(1,self.job.cleanup_calls)

    def test_missing_descendant(self):
        self.job.launch_count = 1
        self.assertEqual('descendant-not-observed',self.run_fixture()['reason'])
        self.assertEqual(1,self.job.cleanup_calls)

    def test_worker_exits(self):
        self.job.launch_count = 0
        self.assertEqual('owned-worker-exited-before-cleanup',self.run_fixture()['reason'])

    def test_launch_failure_cleanup(self):
        self.job.launch_failure = True
        report = self.run_fixture()
        self.assertEqual('native-monitor-operation-failed',report['reason'])
        self.assertEqual('verified-empty',report['cleanup_status'])
        self.assertNotIn('private fixture message',str(report))

    def test_cleanup_failure_stops(self):
        self.job.cleanup_ok = False
        report = self.run_fixture()
        self.assertEqual('STOPPED',report['status'])
        self.assertEqual('unverified',report['cleanup_status'])

    def test_cleanup_detail_forwarded(self):
        self.job.cleanup_ok = False
        self.job.cleanup_detail = 'root-wait-timeout'
        report = self.run_fixture()
        self.assertEqual('unverified',report['cleanup_status'])
        self.assertEqual('root-wait-timeout',report['cleanup_detail'])

    def test_late_sample(self):
        self.job.gap = .9
        self.assertEqual('sample-gap-exceeded',self.run_fixture()['reason'])
        self.assertEqual(1,self.job.cleanup_calls)

    def test_reserve_failure_before_launch(self):
        self.job.ram = 4096*MIB-1
        report = self.run_fixture()
        self.assertEqual('host-ram-reserve',report['reason'])
        self.assertEqual(0,self.job.active)

    def test_rss_failure(self):
        self.job.rss = 128*MIB+1
        self.assertEqual('windows-rss-budget',self.run_fixture()['reason'])

    def test_disk_failure(self):
        self.job.disk = 10*GIB-1
        self.assertEqual('host-disk-reserve',self.run_fixture()['reason'])

    def test_counter_type(self):
        with self.assertRaisesRegex(ProbeStop,'invalid-counter'):
            require_sample({'available_ram_bytes':True})


class EvidenceTests(unittest.TestCase):
    def test_diagnostic_ledger(self):
        with tempfile.TemporaryDirectory() as temp, patch('windows_job_monitor.shutil.disk_usage') as disk:
            disk.return_value.free = 20*GIB
            root = Path(temp)
            run_id = seal_probe(root,{'status':'fixture','formal_gates':'NOT RUN'})
            self.assertEqual({'report.json','manifest.json','SHA256SUMS'}, {p.name for p in (root/run_id).iterdir()})
            self.assertIn('report.json',(root/run_id/'SHA256SUMS').read_text())


class NativeOwnershipTests(unittest.TestCase):
    def setUp(self):
        self.job = object.__new__(WindowsJob)
        self.job.job = 100
        self.job.root = None
        self.calls = []
        def create(*args):
            self.calls.append(('create',args[5],args[4]))
            info = C.cast(args[-1],C.POINTER(ProcessInfo)).contents
            info.hProcess = 201
            info.hThread = 202
            return 1
        self.job.create_process = create
        def init(ptr, count, flags, size):
            C.cast(size,C.POINTER(SIZE)).contents.value = 128
            return int(ptr is not None)
        self.job.init_attributes = init
        self.job.update_attribute = Mock(side_effect=lambda ptr,flags,attr,*a: self.calls.append(('job-attribute',attr)) or 1)
        self.job.delete_attributes = Mock()
        def membership(root, job, owned):
            self.calls.append(('membership',root,job))
            C.cast(owned,C.POINTER(BOOL)).contents.value = 1
            return 1
        self.job.in_job = Mock(side_effect=membership)
        self.job.resume = Mock(side_effect=lambda thread: self.calls.append(('resume',thread)) or 1)
        self.job.close_handle = Mock(return_value=1)
        self.job.terminate_process = Mock(return_value=1)
        self.job.wait = Mock(return_value=0)

    @patch('windows_job_monitor.time.sleep')
    def test_atomic_job_attribute_before_resume(self,_):
        self.job.launch()
        self.assertEqual([('job-attribute',PROC_THREAD_ATTRIBUTE_JOB_LIST),
                          ('create',CREATE_SUSPENDED|CREATE_NO_WINDOW|EXTENDED_STARTUPINFO_PRESENT,False),
                          ('membership',201,100),('resume',202)],self.calls)
        self.job.delete_attributes.assert_called_once()
        self.job.close_handle.assert_called_once_with(202)
        self.job.terminate_process.assert_not_called()

    @patch('windows_job_monitor.time.sleep')
    def test_missing_membership_never_resumes(self,_):
        self.job.in_job.side_effect = None
        self.job.in_job.return_value = 1  # output BOOL remains false
        with self.assertRaisesRegex(ProbeStop,'membership-unverified'): self.job.launch()
        self.job.resume.assert_not_called()
        self.job.terminate_process.assert_called_once_with(201,1)
        self.job.wait.assert_called_once_with(201,1000)

    @unittest.skipUnless(C.sizeof(C.c_void_p)==8,'64-bit ABI layout only')
    def test_64_bit_structure_layout(self):
        for struct,size in [(BasicLimit,64),(ExtendedLimit,144),(JobPids,520),
                            (MemoryStatus,64),(ProcessMemory,72),(StartupInfo,104),(StartupInfoEx,112),(ProcessInfo,24)]:
            with self.subTest(struct=struct.__name__): self.assertEqual(size,C.sizeof(struct))

    def test_cleanup_owned_job_only(self):
        self.job.root = 201
        self.job.pids = Mock(side_effect=[[123,456],[]])
        self.job.terminate_job = Mock(return_value=1)
        self.assertTrue(self.job.cleanup())
        self.job.terminate_job.assert_called_once_with(100,1)
        self.job.terminate_process.assert_not_called()

    def test_cleanup_waits_for_root_signal(self):
        self.job.root = 201
        self.job.pids = Mock(side_effect=[[123,456],[]])
        self.job.terminate_job = Mock(return_value=1)
        self.job.wait.side_effect = lambda handle,millis: 0 if millis > 0 else 0x102
        self.assertTrue(self.job.cleanup())
        self.assertGreater(self.job.wait.call_args.args[1],0)
        self.assertLessEqual(self.job.wait.call_args.args[1],2000)
        self.assertEqual('root-signaled-and-job-empty',self.job.cleanup_detail)

    def test_cleanup_root_timeout(self):
        self.job.root = 201
        self.job.pids = Mock(return_value=[123,456])
        self.job.terminate_job = Mock(return_value=1)
        self.job.wait.return_value = 0x102
        self.assertFalse(self.job.cleanup())
        self.assertEqual('root-wait-timeout',self.job.cleanup_detail)

    def test_cleanup_job_members_remain(self):
        self.job.root = 201
        self.job.pids = Mock(return_value=[123,456])
        self.job.terminate_job = Mock(return_value=1)
        with patch('windows_job_monitor.time.monotonic',side_effect=[0.0,0.01,2.01]):
            self.assertFalse(self.job.cleanup())
        self.assertEqual('job-empty-wait-timeout',self.job.cleanup_detail)

    def test_cleanup_native_error_is_sanitized(self):
        exc = OSError('private fixture message')
        exc.winerror = 5
        self.job.pids = Mock(side_effect=exc)
        self.assertFalse(self.job.cleanup())
        self.assertEqual('native-cleanup-error:winerror=5',self.job.cleanup_detail)

    @unittest.skipUnless(os.name=='posix','Linux process groups only')
    def test_linux_leader_exits_descendant_holds_pipe(self):
        code = ('import subprocess,sys; subprocess.Popen([sys.executable,"-c",'
                '"import time; time.sleep(3)"])')
        with patch('bounded.os.killpg',wraps=os.killpg) as kill:
            with self.assertRaises(subprocess.TimeoutExpired):
                bounded_command([sys.executable,'-c',code],timeout=.3)
            kill.assert_called_once()


if __name__ == '__main__':
    unittest.main(verbosity=2)
