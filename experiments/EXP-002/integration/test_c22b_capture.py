"""C2.2B offline fixtures. No real Windows/NVML or WSL providers."""
import json
import ctypes as C
import sys
import time
import unittest
from datetime import timedelta
from unittest.mock import Mock,patch

import run_capture_c22b as capture
from bounded import GuardStop
from c2_monitor import MIB,GIB,ProbeStop
from windows_capture_session import SessionGuard
from guest_nvml_guard import NvmlGuard,NvmlMemory,GpuGuard
from test_c2_monitor import Clock
import test_adapters as a
import test_windows_provider_runner as v
from discovery import stamp


class FakeNvml:
    provider_version='fixture-1'
    def __init__(self): self.values={a.UUID1.lower():(4096*MIB,2048*MIB)}
    def sample(self): return self.values.copy()


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.clock=Clock();self.nvml=FakeNvml();self.guard=SessionGuard(self.clock);self.gpu=GpuGuard(self.nvml,self.clock)
        self.sample={'available_ram_bytes':8*GIB,'free_disk_bytes':20*GIB,'tree_rss_bytes':60*MIB,'active_job_processes':1}
    def test_guard_covers_boundaries(self):
        self.guard.sample(self.sample);self.clock.sleep(.45);self.guard.sample(self.sample)
        self.assertEqual(450,self.guard.report()['max_sample_gap_ms'])
    def test_guard_gap(self):
        self.guard.sample(self.sample);self.clock.sleep(1.01)
        with self.assertRaisesRegex(ProbeStop,'host-session-sample-gap-exceeded'): self.guard.sample(self.sample)
    def test_guard_rss(self):
        self.sample['tree_rss_bytes']=129*MIB
        with self.assertRaisesRegex(ProbeStop,'windows-rss-budget'): self.guard.sample(self.sample)
        self.assertEqual(129*MIB,self.guard.report()['sampled_peak_windows_tree_rss_bytes'])
        self.assertEqual(129*MIB,self.guard.report()['rejected_sample']['tree_rss_bytes'])
    def test_guard_identity_changes(self):
        self.gpu.sample(True);self.nvml.values={a.UUID2.lower():(4096*MIB,2048*MIB)}
        with self.assertRaisesRegex(ProbeStop,'capacity-or-identity-changed'): self.gpu.sample(True)
    def test_nvml_nvidia_identity_reconcile(self):
        self.gpu.sample(True);self.gpu.reconcile('guest',a.nvidia.parse_csv(a.CSV.replace(', 0, 0, 40',', 2048, 0, 40')))
        self.assertEqual([4096],self.gpu.report()['identity_capacity_comparisons']['guest']['nvml_floor_mib'])
    def test_nvml_nvidia_capacity_mismatch(self):
        self.gpu.sample(True)
        with self.assertRaisesRegex(ProbeStop,'capacity-semantics'): self.gpu.reconcile('host-initial',a.nvidia.parse_csv(a.CSV.replace('4096','8192')))
    def test_nvml_nvidia_identity_mismatch(self):
        self.gpu.sample(True)
        with self.assertRaisesRegex(ProbeStop,'identity-mismatch'): self.gpu.reconcile('host-post',a.nvidia.parse_csv(a.CSV2))
    def test_gpu_throttle_and_deadline(self):
        self.gpu.sample();self.clock.sleep(.1);self.gpu.sample()
        self.assertEqual(1,self.gpu.report()['sample_count'])
        self.clock.sleep(1)
        with self.assertRaisesRegex(ProbeStop,'wsl-nvml-sample-gap'):self.gpu.sample()
    def test_host_guard_independent_of_nvml(self):
        self.guard.sample(self.sample);self.assertNotIn('minimum_dedicated_vram_free_bytes',self.guard.report())
    def test_nvml_memory_v1_layout(self):
        self.assertEqual(24,C.sizeof(NvmlMemory))

    def test_nvml_low_memory_stops(self):
        guard=object.__new__(NvmlGuard);guard.devices={'fixture':1};guard.device_count=lambda:1
        def fill(handle,ptr):
            m=C.cast(ptr,C.POINTER(NvmlMemory)).contents;m.total=4096*MIB;m.free=512*MIB;m.used=3584*MIB;return 0
        guard.memory=fill
        with self.assertRaisesRegex(ProbeStop,'nvml-dedicated-vram-reserve'):guard.sample()

    def test_unused_nvml_used_counter_ignored(self):
        guard=object.__new__(NvmlGuard);guard.devices={'fixture':1};guard.device_count=lambda:1
        def fill(handle,ptr):
            m=C.cast(ptr,C.POINTER(NvmlMemory)).contents;m.total=4096*MIB;m.free=2048*MIB;m.used=2**64-1;return 0
        guard.memory=fill
        self.assertEqual({'fixture':(4096*MIB,2048*MIB)},guard.sample())

    def test_nvml_error_code_only(self):
        with self.assertRaisesRegex(ProbeStop,'nvml-memory-error:6'): NvmlGuard.check(6,'memory')


class IpcTests(unittest.TestCase):
    def test_fragmented_ready_result(self):
        frames=capture.PrivateFrames();self.assertEqual([],frames.feed('stdout',b'{"event":"rea'))
        self.assertEqual(['ready'],frames.feed('stdout',b'dy"}\n'))
        self.assertEqual(['result'],frames.feed('stdout',b'{"event":"result","status":"PASS"}\n'))
        self.assertEqual('PASS',frames.finish()['status'])
    def test_duplicate_ready(self):
        f=capture.PrivateFrames();f.feed('stdout',b'{"event":"ready"}\n')
        with self.assertRaisesRegex(GuardStop,'order-invalid'):f.feed('stdout',b'{"event":"ready"}\n')
    def test_success_without_ready(self):
        f=capture.PrivateFrames();f.feed('stdout',b'{"event":"result","status":"PASS"}\n')
        with self.assertRaisesRegex(GuardStop,'incomplete'):f.finish()
    def test_stopped_before_ready(self):
        f=capture.PrivateFrames();f.feed('stdout',b'{"event":"result","status":"STOPPED"}\n')
        self.assertEqual('STOPPED',f.finish()['status'])
    def test_combined_ipc_cap(self):
        f=capture.PrivateFrames();f.feed('stderr',b'x'*capture.IPC_CAP)
        with self.assertRaisesRegex(GuardStop,'ipc-cap'):f.feed('stdout',b'X')
    def test_invalid_json(self):
        with self.assertRaisesRegex(GuardStop,'ipc-invalid'):capture.PrivateFrames().feed('stdout',b'private fixture junk\n')


class ExchangeTests(unittest.TestCase):
    def test_guest_starts_only_on_ready(self):
        class Guard:
            started=time.monotonic()
            def __call__(self): pass
        guard=Guard();code="import time;print('{\"event\":\"ready\"}',flush=True);time.sleep(.1);print('{\"event\":\"result\",\"status\":\"PASS\"}',flush=True)"
        with patch('run_capture_c22b.guest_collect',return_value='fixture-guest') as guest:
            result,value=capture.exchange([sys.executable,'-c',code],guard)
        self.assertEqual('PASS',result['status']);self.assertEqual('fixture-guest',value);guest.assert_called_once_with(guard)

    def test_failure_before_ready_does_not_probe_guest(self):
        class Guard:
            started=time.monotonic()
            def __call__(self): pass
        code="print('{\"event\":\"result\",\"status\":\"STOPPED\"}');raise SystemExit(1)"
        with patch('run_capture_c22b.guest_collect') as guest:
            result,value=capture.exchange([sys.executable,'-c',code],Guard())
        self.assertEqual('STOPPED',result['status']);self.assertIsNone(value);guest.assert_not_called()


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        reports=[{'provider':n,'status':'PASS','cleanup_status':'verified-empty','natural_job_empty':True,'exit_code':0,**({'minimum_dedicated_vram_free_bytes':2048*MIB} if n=='nvidia' else {})} for n in capture.HOST_SEQUENCE]
        probes={k:{'raw':json.dumps(p.data),'started':stamp(a.START),'finished':stamp(a.END)} for k,p in a.windows_probes().items()}
        raw=a.CSV.replace(', 0, 0, 40',', 2048, 0, 40');probes['nvidia']={'raw':raw,'started':stamp(a.START),'finished':stamp(a.END)};probes['post_nvidia']=probes['nvidia'].copy()
        self.result={'status':'PASS','provider_reports':reports,'host_context':{'target_match':True,'wsl2_registered':True,'backing_drive':'C:'},
                     'host_monitor':{'first_sample_utc':stamp(a.START-timedelta(seconds=1)),'last_sample_utc':stamp(a.END+timedelta(seconds=1)),
                        'sample_count':19,'max_sample_gap_ms':250,'sampled_peak_windows_tree_rss_bytes':100*MIB,
                        'minimum_host_available_ram_bytes':8*GIB,'minimum_host_free_disk_bytes':20*GIB,'minimum_dedicated_vram_free_bytes':2048*MIB},'probes':probes}
        self.guest=(a.linux_probes(),a.probe(a.nvidia.parse_csv(raw)),a.START,a.END)
    def test_integrated_snapshot(self):
        snap,summary=capture.assemble_snapshot(self.result,self.guest,'C:')
        self.assertEqual(0,summary['schema_issue_count']);self.assertFalse(summary['missing_required'])
        self.assertEqual('known',summary['dedicated_capacity_status']);self.assertNotIn(a.UUID1,json.dumps(snap))
    def test_timestamped_snapshot_id(self):
        run_id = 'c2-integrated-20261221T195144392777Z'
        snap, summary = capture.assemble_snapshot(self.result, self.guest, 'C:', run_id)
        self.assertEqual(run_id.lower(), snap['snapshot_id'])
        self.assertEqual(0, summary['schema_issue_count'])
    def test_host_coverage_required(self):
        self.result['host_monitor']['last_sample_utc']=stamp(a.START)
        with self.assertRaisesRegex(GuardStop,'not-enclosing'):capture.assemble_snapshot(self.result,self.guest,'C:')
    def test_host_cleanup_required(self):
        self.result['provider_reports'][0]['cleanup_status']='unverified'
        with self.assertRaisesRegex(GuardStop,'provider-evidence-incomplete'):capture.validate_host(self.result,self.guest,'C:')
    def test_host_gap_required(self):
        self.result['host_monitor']['max_sample_gap_ms']=1000.1
        with self.assertRaisesRegex(GuardStop,'session-sample-gap'):capture.validate_host(self.result,self.guest,'C:')
    def test_host_backing_drive_required(self):
        with self.assertRaisesRegex(GuardStop,'association-unverified'):capture.validate_host(self.result,self.guest,'D:')
    def test_vram_minimum_required(self):
        self.result['provider_reports'][1]['minimum_dedicated_vram_free_bytes']=100*MIB
        with self.assertRaisesRegex(GuardStop,'host-nvidia-reserve'):capture.validate_host(self.result,self.guest,'C:')
    def test_gpu_full_coverage_and_comparisons(self):
        _,summary=capture.assemble_snapshot(self.result,self.guest,'C:')
        gpu={'sample_count':20,'max_sample_gap_ms':250,'minimum_dedicated_vram_free_bytes':2048*MIB,
             'identity_capacity_comparisons':{k:{'status':'consistent-floor-mib'} for k in ('host-initial','host-post','guest')},
             'first_sample_utc':stamp(a.START-timedelta(seconds=1)),'last_sample_utc':stamp(a.END+timedelta(seconds=1))}
        capture.validate_gpu_guard(gpu,summary)
        gpu['identity_capacity_comparisons'].pop('host-post')
        with self.assertRaisesRegex(GuardStop,'identity-comparison-incomplete'):capture.validate_gpu_guard(gpu,summary)
    def test_gpu_window_rejection(self):
        _,summary=capture.assemble_snapshot(self.result,self.guest,'C:')
        gpu={'sample_count':20,'max_sample_gap_ms':250,'minimum_dedicated_vram_free_bytes':2048*MIB,
             'identity_capacity_comparisons':{k:{'status':'consistent-floor-mib'} for k in ('host-initial','host-post','guest')},
             'first_sample_utc':stamp(a.START),'last_sample_utc':stamp(a.START)}
        with self.assertRaisesRegex(GuardStop,'gpu-guard-window-not-enclosing'):capture.validate_gpu_guard(gpu,summary)
    def test_stopped_session_never_passes(self):
        self.result['status']='STOPPED'
        with self.assertRaisesRegex(GuardStop,'host-session-stopped'):capture.validate_host(self.result,self.guest,'C:')
    def test_no_host_probes_missing(self):
        self.result['probes'].pop('memory')
        with self.assertRaisesRegex(GuardStop,'probe-set-incomplete'):capture.validate_host(self.result,self.guest,'C:')


class ClosingWindowTests(unittest.TestCase):
    def setUp(self):
        self.clock=Clock()
        self.summary={'snapshot_collection_started_at':stamp(a.START),
                      'snapshot_collection_finished_at':stamp(a.START+timedelta(seconds=1))}
        self.gpu=Mock()
        self.samples=0
        self.freeze=False
        self.first=a.START-timedelta(seconds=1)
        self.gpu.report.side_effect=lambda:{
            'sample_count':20+self.samples,'max_sample_gap_ms':250,
            'minimum_dedicated_vram_free_bytes':2048*MIB,
            'identity_capacity_comparisons':{k:{'status':'consistent-floor-mib'} for k in ('host-initial','host-post','guest')},
            'first_sample_utc':stamp(self.first),
            'last_sample_utc':stamp(a.START+timedelta(seconds=.904+(0 if self.freeze else self.clock.now)))}
        def sample(force_gpu=False):
            self.assertTrue(force_gpu);self.samples+=1
        self.guard=Mock(side_effect=sample)
        self.guard.gpu=self.gpu
    def test_96ms_tail_closes_with_real_samples(self):
        capture.close_gpu_window(self.guard,self.summary,self.clock,self.clock.sleep)
        self.assertGreaterEqual(self.clock.now,.096)
        self.assertGreaterEqual(self.samples,3)
    def test_frozen_clock_stops_within_bound(self):
        self.freeze=True
        with self.assertRaisesRegex(GuardStop,'gpu-guard-window-not-enclosing'):
            capture.close_gpu_window(self.guard,self.summary,self.clock,self.clock.sleep)
        self.assertLessEqual(self.clock.now,1.00001)
    def test_late_first_sample_not_repaired(self):
        self.first=a.START+timedelta(milliseconds=1)
        with self.assertRaisesRegex(GuardStop,'gpu-guard-window-not-enclosing'):
            capture.close_gpu_window(self.guard,self.summary,self.clock,self.clock.sleep)
        self.assertEqual(1,self.samples)


if __name__=='__main__': unittest.main(verbosity=2)
