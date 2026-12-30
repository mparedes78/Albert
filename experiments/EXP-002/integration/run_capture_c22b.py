"""C2.2B single integrated diagnostic capture; never a formal EXP-002 trial."""
import argparse
from dataclasses import replace
import json
import os
import platform
from pathlib import Path
import re
import selectors
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime,timezone

import run_exp002 as c1
from bounded import bounded_command,GuardStop,process_tree_rss
from discovery import Probe,utcnow,stamp
from c2_monitor import ProbeStop
from guest_nvml_guard import NvmlGuard,GpuGuard
import native_sources as native
import private_provenance as provenance
import provider_versions as versions
import nvidia_adapter as nvidia
import linux_adapter as linux
import windows_adapter as windows

HERE=Path(__file__).resolve().parent
MAX_WINDOW=60.0
IPC_CAP=2**20
HOST_SEQUENCE=['context','nvidia','cpu','memory','available','os','storage','nvidia']
HOST_PROBES={'cpu','memory','available','os','storage','nvidia','post_nvidia'}


def parse_utc(text):
    dt=datetime.fromisoformat(text.replace('Z','+00:00'))
    if dt.utcoffset()!=timezone.utc.utcoffset(dt): raise GuardStop('non-utc-provider-time')
    return dt


class GuestGuard:
    def __init__(self,root,clock=time.monotonic):
        self.root=root;self.clock=clock;self.started=clock();self.last=None
        self.count=0;self.max_gap=0.;self.rss=0;self.ram=None;self.disk=None;self.gpu=None;self.rejected=None
    def __call__(self,force_gpu=False):
        if self.clock()-self.started>MAX_WINDOW: raise GuardStop('capture-deadline')
        if self.gpu is not None: self.gpu.sample(force_gpu)
        rss=c1.strict_int(process_tree_rss(os.getpid()))
        available=c1.strict_int(c1.observation_value(native.linux_memory(),'MemAvailable'))
        disk=min(shutil.disk_usage(Path.home()).free,shutil.disk_usage(self.root).free)
        self.rss=max(self.rss,rss)
        if rss>c1.MAX_RSS:
            self.rejected={'reason':'guest-collector-rss-budget','tree_rss_bytes':rss};raise GuardStop('guest-collector-rss-budget')
        if available<c1.MIN_RAM_GUEST: raise GuardStop('guest-ram-reserve')
        if disk<c1.MIN_DISK: raise GuardStop('guest-disk-reserve')
        now=self.clock()
        if self.last is not None:
            gap=now-self.last;self.max_gap=max(self.max_gap,gap)
            if gap>1: raise GuardStop('guest-sample-gap-exceeded')
        self.last=now;self.count+=1;self.rss=max(self.rss,rss)
        self.ram=available if self.ram is None else min(self.ram,available)
        self.disk=disk if self.disk is None else min(self.disk,disk)
    def command(self,argv,timeout=15):
        remaining=MAX_WINDOW-(self.clock()-self.started)
        if remaining<=0: raise GuardStop('capture-deadline')
        return bounded_command(argv,min(timeout,remaining),self)
    def report(self):
        return {'sample_count':self.count,'max_sample_gap_ms':round(self.max_gap*1000,3),
                'sampled_peak_guest_tree_rss_bytes':self.rss,'minimum_guest_ram_bytes':self.ram,
                'minimum_guest_and_evidence_disk_bytes':self.disk,'rejected_sample':self.rejected}


def worker_argv(guard,drive,distro,inventory_versions=False):
    # Discover pre-existing genuine Windows Python; exclude app execution aliases.
    code=r'$p = Get-Command python.exe -CommandType Application -All -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch "\\WindowsApps\\" } | Select-Object -First 1; if ($null -ne $p) { $p.Source }'
    private=guard.command(['powershell.exe','-NoProfile','-NonInteractive','-Command',code]).strip()
    if not private or any(x in private for x in '\r\n\x00'): raise GuardStop('native-windows-python-not-found')
    exe=guard.command(['wslpath','-u',private]).strip()
    if not Path(exe).is_file() or Path(exe).name.lower()!='python.exe': raise GuardStop('native-python-executable-unverified')
    script=guard.command(['wslpath','-w',str(HERE/'windows_capture_session.py')]).strip()
    return [exe,'-B',script,'--internal-session','--backing-drive',drive,'--distro',distro]+(['--inventory-versions'] if inventory_versions else [])


def guest_collect(guard):
    start=utcnow();old=native.command;native.command=guard.command
    try:
        probes={}
        inventory=getattr(guard,'inventory_versions',False)
        cpu_path=gpu_path=None
        if inventory:
            cpu_path=versions.executable('lscpu')
            gpu_path=versions.executable('nvidia-smi','/usr/lib/wsl/lib/nvidia-smi')
            cpu_fingerprint=versions.fingerprint(cpu_path)
            gpu_fingerprint=versions.fingerprint(gpu_path)
            guard.provider_versions={}
            for name,path,parser in [('guest_lscpu',cpu_path,versions.parse_lscpu_version),
                                     ('guest_nvidia_smi',gpu_path,versions.parse_nvidia_version)]:
                begin=utcnow()
                try: value=parser(guard.command([path,'--version']))
                except (ValueError,OSError,subprocess.SubprocessError):
                    raise GuardStop('guest-version-query-unresolved:'+name) from None
                guard.provider_versions[name]={'value':value,'started':stamp(begin),'finished':stamp(utcnow()),
                                               'continuity':'file-stat-checked'}
        for name,fn in [('memory',native.linux_memory),('cpu',lambda:native.linux_cpu(cpu_path) if inventory else native.linux_cpu()),('features',native.linux_features),
                        ('os',native.linux_os),('affinity',native.linux_affinity),('cgroup',native.linux_cgroup),
                        ('storage',lambda:native.linux_storage(Path.home()))]:
            guard();probes[name]=fn();guard()
        gpu=native.nvidia_query(gpu_path) if inventory else native.nvidia_query()
        if inventory:
            versions.require_same(cpu_fingerprint,cpu_path)
            versions.require_same(gpu_fingerprint,gpu_path)
            probes['cpu']=replace(probes['cpu'],version='util-linux-lscpu-'+guard.provider_versions['guest_lscpu']['value'])
            gpu=replace(gpu,version='nvidia-smi-'+guard.provider_versions['guest_nvidia_smi']['value'])
        guard()
        if c1.gpu_free(gpu)<c1.MIN_VRAM: raise GuardStop('guest-visible-dedicated-vram-reserve')
    finally: native.command=old
    return probes,gpu,start,utcnow()


class PrivateFrames:
    """Only two framed messages allowed. Never print/store the transport text."""
    def __init__(self): self.pending=bytearray();self.total=0;self.stderr=0;self.ready=False;self.result=None
    def feed(self,stream,chunk):
        self.total+=len(chunk)
        if self.total>IPC_CAP: raise GuardStop('private-ipc-cap')
        if stream=='stderr': self.stderr+=len(chunk);return []
        self.pending.extend(chunk);events=[]
        while b'\n' in self.pending:
            line,sep,rest=self.pending.partition(b'\n');self.pending=bytearray(rest)
            try: event=json.loads(line)
            except (ValueError,UnicodeError): raise GuardStop('private-ipc-invalid') from None
            if not isinstance(event,dict) or self.result is not None: raise GuardStop('private-ipc-order-invalid')
            kind=event.get('event')
            if kind=='ready' and not self.ready:
                self.ready=True;events.append('ready')
            elif kind=='result': self.result=event;events.append('result')
            else: raise GuardStop('private-ipc-order-invalid')
        return events
    def finish(self):
        if self.pending or self.result is None or (self.result.get('status')=='PASS' and not self.ready):
            raise GuardStop('private-ipc-incomplete')
        return self.result


def exchange(argv,guard):
    """Overlap guest collection with host session after explicit ready frame."""
    proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    frames=PrivateFrames();guest=None
    try:
        with selectors.DefaultSelector() as sel:
            sel.register(proc.stdout,selectors.EVENT_READ,'stdout');sel.register(proc.stderr,selectors.EVENT_READ,'stderr')
            while sel.get_map():
                guard()
                for key,_ in sel.select(.05):
                    chunk=os.read(key.fileobj.fileno(),8192)
                    if not chunk: sel.unregister(key.fileobj);continue
                    for event in frames.feed(key.data,chunk):
                        if event=='ready': guest=guest_collect(guard)
            guard()
        remaining=MAX_WINDOW-(time.monotonic()-guard.started)
        if remaining<=0: raise GuardStop('capture-deadline')
        while proc.poll() is None:
            guard();time.sleep(.025)
        result=frames.finish()
        if proc.returncode!=0 and result.get('status')=='PASS': raise GuardStop('native-exit-status-mismatch')
        return result,guest
    finally:
        if proc.returncode is None:
            # Scope to the WSL interop process group; not proof of Windows cleanup.
            try: os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            proc.wait(timeout=2)
        proc.stdout.close();proc.stderr.close()


def validate_host(result,guest,drive,inventory_versions=False):
    if result.get('status')!='PASS': raise GuardStop('host-session-stopped')
    reports=result['provider_reports'];monitor=result['host_monitor'];ctx=result['host_context']
    sequence=HOST_SEQUENCE[:2]+['nvidia-version']+HOST_SEQUENCE[2:] if inventory_versions else HOST_SEQUENCE
    if [r['provider'] for r in reports]!=sequence or any(r['status']!='PASS' or r['cleanup_status']!='verified-empty' or not r['natural_job_empty'] or r['exit_code']!=0 for r in reports):
        raise GuardStop('host-provider-evidence-incomplete')
    if ctx.get('target_match') is not True or ctx.get('wsl2_registered') is not True or ctx.get('backing_drive')!=drive:
        raise GuardStop('host-context-association-unverified')
    if c1.strict_int(monitor['sample_count'])<2 or not isinstance(monitor['max_sample_gap_ms'],(int,float)) or not 0<=monitor['max_sample_gap_ms']<=1000:
        raise GuardStop('host-session-sample-gap')
    if c1.strict_int(monitor['sampled_peak_windows_tree_rss_bytes'])>c1.MAX_RSS: raise GuardStop('host-session-rss-budget')
    for field,minimum in [('minimum_host_available_ram_bytes',c1.MIN_RAM_HOST),('minimum_host_free_disk_bytes',c1.MIN_DISK)]:
        if c1.strict_int(monitor[field])<minimum: raise GuardStop('host-session-reserve-breach')
    for r in reports:
        if r['provider']=='nvidia' and c1.strict_int(r.get('minimum_dedicated_vram_free_bytes'))<c1.MIN_VRAM:
            raise GuardStop('host-nvidia-reserve')
    if inventory_versions:
        v=result.get('host_nvidia_cli_version')
        if not isinstance(v,dict) or not isinstance(v.get('value'),str) or not re.fullmatch(versions.VERSION,v['value']) or v.get('continuity')!='file-stat-checked':
            raise GuardStop('host-nvidia-version-unresolved')
        if not parse_utc(monitor['first_sample_utc'])<=parse_utc(v['started'])<=parse_utc(v['finished'])<=parse_utc(monitor['last_sample_utc']):
            raise GuardStop('host-version-window-not-enclosed')
    if guest is None: raise GuardStop('guest-capture-missing')
    gs,ge=guest[2:]
    if not parse_utc(monitor['first_sample_utc'])<=gs<=ge<=parse_utc(monitor['last_sample_utc']):
        raise GuardStop('host-guest-monitor-window-not-enclosing')
    if set(result['probes'])!=HOST_PROBES: raise GuardStop('host-probe-set-incomplete')


def assemble_snapshot(result,guest,drive,snapshot_id='c22b-integrated-preview',inventory_versions=False):
    validate_host(result,guest,drive,inventory_versions)
    win={}; hg=None
    for name,record in result['probes'].items():
        if name=='post_nvidia': continue
        data=nvidia.parse_csv(record['raw']) if name=='nvidia' else json.loads(record['raw'])
        # Actual exact executable provenance remains pending; no invented version.
        probe=Probe(data,parse_utc(record['started']),parse_utc(record['finished']),version=('nvidia-smi-'+result['host_nvidia_cli_version']['value'] if name=='nvidia' and inventory_versions else 'native-provider-version-unverified'))
        if name=='nvidia': hg=probe
        else: win[name]=probe
    gp,gg,gs,ge=guest
    start=min([gs,hg.started]+[p.started for p in win.values()]);end=max([ge,hg.finished]+[p.finished for p in win.values()])
    # All provider windows must be inside the sampled host window, not just guest.
    monitor=result['host_monitor']
    if start<parse_utc(monitor['first_sample_utc']) or end>parse_utc(monitor['last_sample_utc']):
        raise GuardStop('provider-window-outside-host-monitor')
    snap,findings,capacity=c1.assemble(windows.normalize(win),linux.normalize(gp),nvidia.normalize(hg,'host-001','host',True),nvidia.normalize(gg,'guest-001','guest',True),True,snapshot_id.lower(),start,end)
    snap['extensions']={'albertiq.integrated-preview':True}
    statuses,missing=c1.status_summary(snap);issues=c1.validate(snap)
    return snap,{'observation_status_counts':statuses,'missing_required':missing,'schema_issue_count':len(issues),
                 'reconciliation':findings,'dedicated_capacity_status':capacity.status,'dedicated_capacity_bytes':capacity.value,
                 'snapshot_collection_started_at':stamp(start),'snapshot_collection_finished_at':stamp(end)}


def validate_gpu_guard(gpu,summary):
    if c1.strict_int(gpu['sample_count'])<2 or not 0<=gpu['max_sample_gap_ms']<=1000:
        raise GuardStop('gpu-guard-coverage-incomplete')
    if c1.strict_int(gpu['minimum_dedicated_vram_free_bytes'])<c1.MIN_VRAM:
        raise GuardStop('gpu-guard-reserve-breach')
    comparisons=gpu['identity_capacity_comparisons']
    if set(comparisons)!={'host-initial','host-post','guest'} or any(v.get('status')!='consistent-floor-mib' for v in comparisons.values()):
        raise GuardStop('gpu-guard-identity-comparison-incomplete')
    if not parse_utc(gpu['first_sample_utc'])<=parse_utc(summary['snapshot_collection_started_at'])<=parse_utc(summary['snapshot_collection_finished_at'])<=parse_utc(gpu['last_sample_utc']):
        raise GuardStop('gpu-guard-window-not-enclosing')


def close_gpu_window(guard,summary,clock=time.monotonic,wait=time.sleep):
    """Take real closing samples; never rewrite UTC or relax coverage.

    Host and WSL UTC clocks may differ briefly. Extend only the sampled
    tail by at most one second under the original capture and reserve guards.
    """
    end=parse_utc(summary['snapshot_collection_finished_at'])
    start=parse_utc(summary['snapshot_collection_started_at'])
    deadline=clock()+1.0
    while True:
        guard(force_gpu=True)
        gpu=guard.gpu.report()
        if parse_utc(gpu['first_sample_utc'])>start:
            raise GuardStop('gpu-guard-window-not-enclosing')
        if clock()>deadline:
            raise GuardStop('gpu-guard-window-not-enclosing')
        if parse_utc(gpu['last_sample_utc'])>=end:
            validate_gpu_guard(gpu,summary)
            return
        remaining=deadline-clock()
        if remaining<=0:
            raise GuardStop('gpu-guard-window-not-enclosing')
        wait(min(.05,remaining))


def capture(root,drive,retain_private=False,inventory_versions=False):
    report={'kind':'C2.2B-single-integrated-diagnostic-not-formal-execution','status':'STOPPED','formal_gates':'NOT RUN',
            'limitations':['not one of three formal snapshots; exact provider versions, complete raw source evidence and privacy export pending',
                           'host, guest and GPU sampling not atomic or continuous proof; WSL NVML v1 compared with host and guest nvidia-smi floor MiB',
                           'Windows native session completion is not inferred from WSL process termination']}
    guard=GuestGuard(root);snap=None;nvml=None
    guard.inventory_versions=inventory_versions
    try:
        if platform.system()!='Linux' or 'microsoft' not in platform.release().lower(): raise GuardStop('target-is-not-wsl')
        distro=os.environ.get('WSL_DISTRO_NAME','')
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,127}',distro) or not re.fullmatch(r'[A-Z]:',drive): raise GuardStop('target-context-invalid')
        guard()
        try: nvml=NvmlGuard()
        except AttributeError: raise GuardStop('wsl-nvml-symbol-unavailable') from None
        except OSError: raise GuardStop('wsl-nvml-load-failed') from None
        guard.gpu=GpuGuard(nvml);guard(force_gpu=True)
        result,guest=exchange(worker_argv(guard,drive,distro,inventory_versions),guard)
        # These fields are designed to be non-identifying; raw IPC probes are never included.
        report.update(host_status=result.get('status'),host_reason=result.get('reason'),host_monitor=result.get('host_monitor'),
                      host_provider_reports=result.get('provider_reports'),host_context=result.get('host_context'))
        validate_host(result,guest,drive,inventory_versions)
        guard(force_gpu=True)
        for source,key in [('host-initial','nvidia'),('host-post','post_nvidia')]:
            guard.gpu.reconcile(source,nvidia.parse_csv(result['probes'][key]['raw']))
        guard.gpu.reconcile('guest',guest[1].data)
        snap,summary=assemble_snapshot(result,guest,drive,root.name,inventory_versions);report.update(summary)
        if retain_private:
            bundle=provenance.build_bundle(result,guest,snap,nvml.provider_version,guard.provider_versions if inventory_versions else None)
            review=provenance.verify_bundle(bundle,snap)
            guard(force_gpu=True)
            provenance.write_private_bundle(root,bundle)
            report['private_source_review']=review
            if inventory_versions:
                report['provider_version_review']={
                    'selected_cli_versions':{k:v['value'] for k,v in bundle['version_inventory']['selected_cli_versions'].items()},
                    'exact_provider_versions_or_hashes_pending':bundle['version_inventory']['exact_provider_versions_or_hashes_pending']}
        close_gpu_window(guard,summary)
        if summary['missing_required'] or summary['schema_issue_count'] or summary['dedicated_capacity_status']!='known' or statuses_have_errors(summary):
            report['reason']='snapshot-requires-review';report['status']='REVIEW'
        else: report['status']='INTEGRATED-CAPTURE-PROBE-PASS';report['reason']=None
    except (GuardStop,ProbeStop) as exc: report['reason']=str(exc)
    except (OSError,ValueError,RuntimeError,KeyError,TypeError,subprocess.SubprocessError): report['reason']='capture-operation-failed'
    finally:
        if nvml is not None:
            try: nvml.close()
            except (OSError,ProbeStop): report.update(status='STOPPED',reason='wsl-nvml-shutdown-failed')
    report['gpu_monitor']=guard.gpu.report() if guard.gpu else None
    report['guest_monitor']=guard.report();report['elapsed_ms']=round((time.monotonic()-guard.started)*1000,3)
    if report['elapsed_ms']>MAX_WINDOW*1000: report.update(status='STOPPED',reason='capture-deadline')
    return report,snap


def statuses_have_errors(summary):
    return any(count for name,count in summary['observation_status_counts'].items() if name in ('error','conflict'))


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--probe',action='store_true',required=True);parser.add_argument('--backing-drive',required=True);parser.add_argument('--retain-private-source',action='store_true');parser.add_argument('--inventory-versions',action='store_true')
    args=parser.parse_args()
    if args.inventory_versions and not args.retain_private_source: parser.error('--inventory-versions requires --retain-private-source')
    root=Path.home()/'AlbertIQ'/'evidence'/'EXP-002'/'c2-integrated'
    if shutil.disk_usage(Path.home()).free<c1.MIN_DISK: print('STOPPED: evidence-disk-reserve');return 2
    root.mkdir(parents=True,exist_ok=True,mode=0o700);run=root/('c2-integrated-'+utcnow().strftime('%Y%m%dT%H%M%S%fZ'));run.mkdir(mode=0o700);os.umask(0o077)
    report,snap=capture(run,args.backing_drive,args.retain_private_source,args.inventory_versions)
    if snap is not None: c1.safe_write(run,'snapshot.private.json',snap)
    c1.safe_write(run,'report.json',report)
    names=['provider_versions.py','private_provenance.py','run_capture_c22b.py','windows_capture_session.py','guest_nvml_guard.py','windows_provider_runner.py','windows_job_monitor.py','c2_monitor.py','host_context.ps1','run_exp002.py','bounded.py']
    source_paths=[HERE/x for x in names]+[HERE.parent/'adapters'/x for x in ['discovery.py','native_sources.py','linux_adapter.py','windows_adapter.py','windows_inventory.ps1','nvidia_adapter.py']]+[HERE.parent/'contract'/x for x in ['node-capability.schema.json','validate_snapshot.py']]
    c1.safe_write(run,'manifest.json',{'phase':'C2.2B-integrated-diagnostic','contract':'0.1.0-draft','source_hashes':{p.name:c1.digest(p) for p in source_paths}})
    c1.seal(run);c1.verify(run)
    print(json.dumps(report,indent=2,allow_nan=False));print('Evidence integrity: PASS');print('Evidence run ID:',run.name)
    return 0 if report['status']=='INTEGRATED-CAPTURE-PROBE-PASS' else 1


if __name__=='__main__': sys.exit(main())
