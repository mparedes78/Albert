"""C2.2B internal Windows worker: one host capture, no formal run, no network.
Stdout is private IPC to the WSL coordinator, not a human-facing export.
"""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import re
import sys
import time

from c2_monitor import MIB,MAX_GAP,ProbeStop,require_sample
from windows_job_monitor import WindowsJob
import provider_versions as versions
from windows_provider_runner import CapturePipes,fixed_argv,supervise

WINDOWS_BUDGET=50.0
SEQUENCE=('context','nvidia','cpu','memory','available','os','storage','nvidia')
IPC_CAP=MIB


def utc(): return datetime.now(timezone.utc).isoformat(timespec='microseconds')


class SessionGuard:
    """Host-only resource samples; WSL owns the separate NVML guard in R1."""
    def __init__(self,clock=time.monotonic):
        self.clock=clock;self.last=None;self.started_at=None;self.finished_at=None
        self.count=0;self.attempted=0;self.max_gap=0.;self.rss=0;self.ram=None;self.disk=None;self.rejected=None
    def sample(self,item):
        self.attempted+=1
        # Preserve the exact violating numeric sample before checking the budget.
        if all(type(item.get(k)) is int and item[k]>=0 for k in ('tree_rss_bytes','available_ram_bytes','free_disk_bytes','active_job_processes')):
            self.rss=max(self.rss,item['tree_rss_bytes'])
            self.ram=item['available_ram_bytes'] if self.ram is None else min(self.ram,item['available_ram_bytes'])
            self.disk=item['free_disk_bytes'] if self.disk is None else min(self.disk,item['free_disk_bytes'])
        try:
            require_sample(item);now=self.clock()
            if self.last is not None:
                gap=now-self.last;self.max_gap=max(gap,self.max_gap)
                if gap>MAX_GAP: raise ProbeStop('host-session-sample-gap-exceeded')
            else: self.started_at=utc()
            self.last=now;self.finished_at=utc();self.count+=1
            return item
        except ProbeStop as exc:
            self.rejected={'reason':str(exc),**{k:v for k,v in item.items() if k in ('tree_rss_bytes','available_ram_bytes','free_disk_bytes','active_job_processes') and type(v) is int}}
            raise
    def report(self):
        return {'first_sample_utc':self.started_at,'last_sample_utc':self.finished_at,'sample_count':self.count,
                'attempted_sample_count':self.attempted,'max_sample_gap_ms':round(self.max_gap*1000,3),
                'sampled_peak_windows_tree_rss_bytes':self.rss,'minimum_host_available_ram_bytes':self.ram,
                'minimum_host_free_disk_bytes':self.disk,'rejected_sample':self.rejected}


class SessionJob(WindowsJob):
    def __init__(self,drive,guard): super().__init__(drive);self.guard=guard
    def sample(self): return self.guard.sample(super().sample())


def emit(obj):
    data=json.dumps(obj,separators=(',',':'),allow_nan=False)
    if len(data.encode())>IPC_CAP: raise ProbeStop('private-ipc-cap')
    print(data,flush=True)


def session(drive,distro,inventory_versions=False):
    started=time.monotonic();results=[];probes={};guard=None;reason=None;context=None;ready=False
    version_record=None; gpu_fingerprint=None
    try:
        guard=SessionGuard()
        sequence=SEQUENCE[:2]+('nvidia-version',)+SEQUENCE[2:] if inventory_versions else SEQUENCE
        for provider in sequence:
            setup=time.monotonic();remaining=min(15,WINDOWS_BUDGET-(setup-started))
            if remaining<=2: raise ProbeStop('host-session-deadline')
            argv=fixed_argv(provider,drive,distro);job=None;pipes=None
            if inventory_versions and provider in ('nvidia','nvidia-version'):
                if gpu_fingerprint is None: gpu_fingerprint=versions.fingerprint(argv[0])
                else: versions.require_same(gpu_fingerprint,argv[0])
            begin=utc()
            try:
                job=SessionJob(drive,guard);pipes=CapturePipes()
                report,raw=supervise(provider,job,pipes,argv,remaining-(time.monotonic()-setup))
                finish=utc();results.append(report)
                if report['status']!='PASS' or raw is None: raise ProbeStop('host-provider-stopped:'+provider)
            finally:
                if pipes is not None: pipes.close()
                if job is not None: job.close()
            if inventory_versions and provider in ('nvidia','nvidia-version'):
                versions.require_same(gpu_fingerprint,argv[0])
            if provider=='nvidia-version':
                version_record={'value':versions.parse_nvidia_version(raw.decode('utf-8-sig')),
                                'started':begin,'finished':finish,
                                'continuity':'file-stat-checked'}
            elif provider=='context':
                parsed=json.loads(raw)
                if parsed['backing_drive']!=drive: raise ProbeStop('backing-drive-changed')
                context={'target_match':True,'wsl2_registered':True,'backing_drive':drive,
                         'power_profile':parsed.get('power_profile','unknown'),
                         'powershell_version':parsed.get('powershell_version','unknown')}
            elif provider=='nvidia':
                if not ready:
                    probes[provider]={'started':begin,'finished':finish,'raw':raw.decode('utf-8-sig')}
                    ready=True;emit({'event':'ready','first_host_sample_utc':guard.started_at})
                else: probes['post_nvidia']={'started':begin,'finished':finish,'raw':raw.decode('utf-8-sig')}
            else: probes[provider]={'started':begin,'finished':finish,'raw':raw.decode('utf-8-sig')}
        if time.monotonic()-started>WINDOWS_BUDGET: raise ProbeStop('host-session-deadline')
    except ProbeStop as exc: reason=str(exc)
    except (OSError,ValueError,RuntimeError,TypeError,KeyError,AttributeError): reason='native-session-operation-failed'
    if time.monotonic()-started>WINDOWS_BUDGET: reason=reason or 'host-session-deadline'
    return {'event':'result','status':'PASS' if reason is None and ready else 'STOPPED',
            'reason':reason,'formal_gates':'NOT RUN','provider_reports':results,
            'host_monitor':guard.report() if guard else None,'host_context':context,
            'probes':probes if reason is None and ready else {},
            'host_nvidia_cli_version':version_record if reason is None else None}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--internal-session',action='store_true',required=True)
    parser.add_argument('--backing-drive',required=True);parser.add_argument('--distro',required=True);parser.add_argument('--inventory-versions',action='store_true')
    args=parser.parse_args()
    if os.name!='nt' or os.environ.get('COMPUTERNAME','').upper()!='MAXIOMEN' or sys.stdout.isatty():
        emit({'event':'result','status':'STOPPED','reason':'internal-target-ipc-required','formal_gates':'NOT RUN'});return 2
    result=session(args.backing_drive,args.distro,args.inventory_versions);emit(result)
    return 0 if result['status']=='PASS' else 1


if __name__=='__main__': sys.exit(main())
