"""C2.2A: allowlisted Windows provider lifecycle diagnostic, not formal execution.
Uses the validated native job object and existing read-only inventory adapters.
Provider text exists only in bounded in-memory buffers and is never printed.
"""
import argparse
import ctypes as C
import csv
from ctypes import wintypes as W
import hashlib
import json
import os
import platform
from pathlib import Path
import re
import shutil
import sys
import time
from datetime import datetime, timezone

from c2_monitor import MIB, MIN_DISK, MAX_GAP, ProbeStop, require_sample
from windows_job_monitor import WindowsJob, DWORD, BOOL, PTR, bind, checked

HERE = Path(__file__).resolve().parent
ADAPTERS = HERE.parent/'adapters'
sys.path.insert(0,str(ADAPTERS))
import nvidia_adapter as nvidia
import windows_adapter as windows

MAX_OUTPUT = MIB
MAX_PROVIDER_SECONDS = 15.0
MAX_DIAGNOSTIC_SECONDS = 60.0
CLEANUP_SECONDS = 2.0
TARGET_GAP = 0.25
POLL_SECONDS = 0.025
GPU_RESERVE = 1024*MIB
PROVIDERS = ('nvidia','cpu','memory','available','os','storage','nvidia')


class CapturePipes:
    """Windows anonymous pipes; only explicit standard handles are inherited."""
    def __init__(self):
        if os.name != 'nt':
            raise ProbeStop('native-windows-python-required')
        import msvcrt
        self.fds = []
        self.readers = {}
        self.writers = []
        self.eof = set()
        self.handles = {}
        self.child_handles = ()
        try:
            null = os.open(os.devnull,os.O_RDONLY)
            self.fds.append(null); self.writers.append(null)
            os.set_inheritable(null,True)
            children = [msvcrt.get_osfhandle(null)]
            for name in ('stdout','stderr'):
                r,w = os.pipe()
                self.fds.extend((r,w)); self.writers.append(w)
                msvcrt.setmode(r,os.O_BINARY)
                os.set_inheritable(r,False); os.set_inheritable(w,True)
                self.readers[name] = r
                self.handles[name] = msvcrt.get_osfhandle(r)
                children.append(msvcrt.get_osfhandle(w))
            self.child_handles = tuple(children)
            kernel = C.WinDLL('kernel32',use_last_error=True)
            self.peek = bind(kernel,'PeekNamedPipe',BOOL,W.HANDLE,PTR,DWORD,PTR,C.POINTER(DWORD),PTR)
        except BaseException:
            self.close()
            raise

    def _close_fd(self, fd):
        if fd in self.fds:
            self.fds.remove(fd)
            os.close(fd)

    def close_child_handles(self):
        for fd in self.writers:
            self._close_fd(fd)

    def read_available(self):
        """At most one small nonblocking chunk per stream per polling iteration."""
        chunks = []
        for name,fd in self.readers.items():
            if name in self.eof:
                continue
            available = DWORD()
            if not self.peek(self.handles[name],None,0,None,C.byref(available),None):
                if C.get_last_error() in (109,233):  # closed pipe / no writer
                    self.eof.add(name)
                    continue
                raise C.WinError(C.get_last_error())
            if available.value:
                chunk = os.read(fd,min(8192,available.value))
                if chunk:
                    chunks.append((name,chunk))
                else:
                    self.eof.add(name)
        return chunks

    @property
    def drained(self):
        return self.eof == set(self.readers)

    def close(self):
        for fd in list(self.fds):
            self._close_fd(fd)


def fixed_argv(provider, drive, distro=None):
    """Resolve fixed installed executables; no shell, caller-supplied command or flags."""
    if not re.fullmatch(r'[A-Z]:',drive):
        raise ProbeStop('invalid-backing-drive')
    if provider in ('nvidia','nvidia-version'):
        root = Path(os.environ.get('SystemRoot','C:/Windows'))
        candidates = (root/'System32'/'nvidia-smi.exe',
                      Path(os.environ.get('ProgramFiles','C:/Program Files'))/'NVIDIA Corporation'/'NVSMI'/'nvidia-smi.exe')
        exe = next((p.resolve() for p in candidates if p.is_file()),None)
        if exe is None:
            found = shutil.which('nvidia-smi.exe')
            if found:
                exe = Path(found).resolve()
                if exe.is_relative_to(HERE.parent.parent):
                    raise ProbeStop('unexpected-provider-location')
        if exe is None or not exe.is_file() or exe.name.lower()!='nvidia-smi.exe':
            raise ProbeStop('host-nvidia-provider-not-found')
        if provider=='nvidia-version': return [str(exe),'--version']
        return [str(exe),'--query-gpu='+','.join(nvidia.FIELDS),'--format=csv,noheader,nounits']
    if provider not in ('context','cpu','memory','available','os','storage'):
        raise ProbeStop('provider-not-allowlisted')
    exe = Path(os.environ.get('SystemRoot','C:/Windows'))/'System32'/'WindowsPowerShell'/'v1.0'/'powershell.exe'
    if not exe.is_file():
        raise ProbeStop('windows-powershell-not-found')
    if provider=='context':
        if not isinstance(distro,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,127}',distro):
            raise ProbeStop('invalid-distribution-alias')
        script=HERE/'host_context.ps1'
        if not script.is_file(): raise ProbeStop('host-context-script-not-found')
        return [str(exe.resolve()),'-NoLogo','-NoProfile','-NonInteractive','-File',str(script),'-Distro',distro]
    script = ADAPTERS/'windows_inventory.ps1' 
    if not script.is_file():
        raise ProbeStop('windows-inventory-script-not-found')
    return [str(exe.resolve()),'-NoLogo','-NoProfile','-NonInteractive','-File',str(script),'-Query',provider,'-Drive',drive]


def validate_output(provider, raw):
    """Use original parsers; only emit validation status and reserve counter, never raw fields."""
    try:
        text = raw.decode('utf-8-sig')
        if provider == 'nvidia-version':
            from provider_versions import parse_nvidia_version
            return {'nvidia_cli_version':parse_nvidia_version(text)}
        if provider == 'nvidia':
            rows = nvidia.parse_csv(text)
            if not rows:
                raise ProbeStop('required-gpu-not-enumerated')
            if any(not nvidia.UUID.fullmatch(row['uuid']) for row in rows):
                raise ProbeStop('gpu-identity-unverified')
            if len({row['uuid'].lower() for row in rows}) != len(rows):
                raise ProbeStop('gpu-identity-duplicate')
            free = [nvidia.numeric(row['memory.free'],MIB) for row in rows]
            total = [nvidia.numeric(row['memory.total'],MIB) for row in rows]
            if any(f.status!='known' or t.status!='known' or f.value>t.value for f,t in zip(free,total)):
                raise ProbeStop('required-gpu-capacity-invalid')
            minimum = min(f.value for f in free)
            if minimum < GPU_RESERVE:
                raise ProbeStop('dedicated-vram-reserve')
            if any(nvidia.temperature(row['temperature.gpu']).status=='error' or nvidia.percent(row['utilization.gpu']).status=='error' for row in rows):
                raise ProbeStop('optional-gpu-telemetry-malformed')
            if any(not row['name'] or not row['driver_version'] for row in rows):
                raise ProbeStop('required-gpu-inventory-invalid')
            return {'minimum_dedicated_vram_free_bytes':minimum}
        value = json.loads(text)
        if not isinstance(value,dict):
            raise ProbeStop('provider-output-invalid')
        def integer(key):
            v=value.get(key)
            if type(v) is not int or v < 0:
                raise ProbeStop('provider-output-invalid')
            return v
        if provider == 'context':
            if value.get('target_match') is not True or value.get('registered_matches')!=1 or value.get('wsl_version')!=2 or not isinstance(value.get('backing_drive'),str) or not re.fullmatch(r'[A-Z]:',value['backing_drive']):
                raise ProbeStop('host-context-association-unverified')
        elif provider == 'cpu':
            rows=value.get('rows')
            if any(x.status!='known' for x in (windows.architecture(rows),windows.sum_counts(rows,'NumberOfCores'),windows.sum_counts(rows,'NumberOfLogicalProcessors'))):
                raise ProbeStop('provider-output-invalid')
        elif provider == 'memory':
            if windows.sum_counts(value.get('rows'),'Capacity').status!='known':
                raise ProbeStop('provider-output-invalid')
        elif provider == 'available':
            from c2_monitor import MIN_HOST_RAM
            if integer('AvailableBytes')<MIN_HOST_RAM:
                raise ProbeStop('host-ram-reserve-provider')
        elif provider == 'storage':
            if integer('FreeSpace')>integer('Size'):
                raise ProbeStop('provider-output-invalid')
            if integer('FreeSpace')<MIN_DISK:
                raise ProbeStop('host-disk-reserve-provider')
        elif provider == 'os':
            if value.get('family')!='Windows' or not isinstance(value.get('Version'),str) or not value['Version']:
                raise ProbeStop('provider-output-invalid')
        else:
            raise ProbeStop('provider-not-allowlisted')
        return {}
    except (UnicodeError,ValueError,KeyError,TypeError,csv.Error):
        raise ProbeStop('provider-output-invalid') from None


def supervise(provider, job, pipes, argv, budget=MAX_PROVIDER_SECONDS, clock=time.monotonic, sleep=time.sleep):
    """Sample, drain bounded pipes and verify root exit plus job cleanup within budget."""
    started=clock(); limit=min(budget,MAX_PROVIDER_SECONDS)
    work_deadline=started+limit-CLEANUP_SECONDS
    buffers={'stdout':bytearray(),'stderr':bytearray()}
    total=0; samples=[]; gaps=[]; last=None; churn=0; reason=None; cleanup='unverified'; fields={}
    exit_code=None; natural_empty=False
    def sample():
        nonlocal last,churn
        # Real providers can exit or create a child during PID enumeration.
        # Retry only membership churn, record it, and never extend the gap.
        while True:
            try:
                item=require_sample(job.sample()); break
            except ProbeStop as exc:
                if str(exc)!='job-membership-changed-during-sample': raise
                churn+=1
                if clock() > min(work_deadline,(last if last is not None else started)+MAX_GAP):
                    raise ProbeStop('sample-churn-deadline') from None
                sleep(0.005)
        now=clock(); gap=now-(last if last is not None else started)
        gaps.append(gap);last=now;samples.append(item)
        if gap>MAX_GAP: raise ProbeStop('sample-gap-exceeded')
    try:
        if limit<=CLEANUP_SECONDS: raise ProbeStop('insufficient-provider-budget')
        sample()
        if samples[-1]['active_job_processes']!=0: raise ProbeStop('job-not-empty-before-launch')
        job.launch_command(argv,capture=pipes)
        pipes.close_child_handles()
        sample()
        while True:
            if clock()>work_deadline: raise ProbeStop('provider-deadline')
            for name,chunk in pipes.read_available():
                total+=len(chunk)
                if total>MAX_OUTPUT: raise ProbeStop('provider-output-cap')
                buffers[name].extend(chunk)
            exit_code=job.exit_code()
            if exit_code is not None and pipes.drained:
                # Require natural exit of all members; forced cleanup cannot
                # turn a provider with a lingering descendant into a success.
                if not job.pids():
                    natural_empty=True
                    sample(); break
            if clock()-last>=TARGET_GAP: sample()
            # Always revisit guards during a flood or slow provider.
            sleep(POLL_SECONDS)
        if exit_code!=0: raise ProbeStop('provider-nonzero-exit')
        if max(s['active_job_processes'] for s in samples)==0:
            raise ProbeStop('provider-not-observed-active')
        fields=validate_output(provider,bytes(buffers['stdout']))
    except ProbeStop as exc:
        reason=str(exc)
    except (OSError,ValueError,RuntimeError,TypeError,KeyError):
        reason='native-provider-operation-failed'
    finally:
        try:
            pipes.close_child_handles()
        except OSError:
            reason=reason or 'pipe-close-failed'
        try:
            cleanup='verified-empty' if job.cleanup() else 'unverified'
        except (OSError,ValueError,RuntimeError,TypeError):
            cleanup='unverified'
        try:
            # Post-cleanup sample is separate from active cadence; measure its
            # reserves and job emptiness rather than claiming continuous proof.
            post=require_sample(job.sample()); samples.append(post)
            if post['active_job_processes']!=0:
                cleanup='unverified';reason=reason or 'job-not-empty-after-cleanup'
        except (ProbeStop,OSError,ValueError,RuntimeError,TypeError,KeyError):
            reason=reason or 'post-sample-failed'
        if cleanup!='verified-empty': reason=reason or 'cleanup-unverified'
        pipes.close()
    elapsed=clock()-started
    if elapsed>limit: reason=reason or 'provider-total-deadline'
    def ext(key,fn): return fn(s[key] for s in samples) if samples else None
    report={'provider':provider,'status':'PASS' if reason is None else 'STOPPED','reason':reason,
            'elapsed_ms':round(elapsed*1000,3),'sample_count':len(samples),
            'max_active_sample_gap_ms':round(max(gaps)*1000,3) if gaps else None,
            'membership_churn_retries':churn,'sampled_peak_windows_tree_rss_bytes':ext('tree_rss_bytes',max),
            'minimum_host_available_ram_bytes':ext('available_ram_bytes',min),
            'minimum_host_free_disk_bytes':ext('free_disk_bytes',min),
            'maximum_owned_job_processes':ext('active_job_processes',max),
            'exit_code':exit_code,'natural_job_empty':natural_empty,
            'stdout_bytes':len(buffers['stdout']),'stderr_bytes':len(buffers['stderr']),'observed_output_bytes':total,
            'cleanup_status':cleanup,'cleanup_detail':getattr(job,'cleanup_detail',None),**fields}
    # Return the bounded raw stdout only in memory to a future trusted caller.
    return report,bytes(buffers['stdout']) if reason is None else None


def diagnostic(drive):
    started=time.monotonic(); results=[]; reason=None
    for provider in PROVIDERS:
        provider_started=time.monotonic()
        remaining=MAX_DIAGNOSTIC_SECONDS-(time.monotonic()-started)
        if remaining<=CLEANUP_SECONDS:
            reason='diagnostic-deadline'; break
        job=None; pipes=None
        try:
            argv=fixed_argv(provider,drive)
            job=WindowsJob(drive); pipes=CapturePipes()
            remaining=min(MAX_DIAGNOSTIC_SECONDS-(time.monotonic()-started),
                          MAX_PROVIDER_SECONDS-(time.monotonic()-provider_started))
            report,_=supervise(provider,job,pipes,argv,remaining)
            report['total_elapsed_ms']=round((time.monotonic()-provider_started)*1000,3)
            if report['total_elapsed_ms']>MAX_PROVIDER_SECONDS*1000:
                report.update(status='STOPPED',reason=report['reason'] or 'provider-total-deadline')
            results.append(report)
            if report['status']!='PASS':
                reason='provider-stopped:'+provider; break
        except (ProbeStop,OSError,ValueError,RuntimeError) as exc:
            reason=str(exc) if isinstance(exc,ProbeStop) else 'provider-initialization-failed'; break
        finally:
            if pipes is not None: pipes.close()
            if job is not None: job.close()
    elapsed=time.monotonic()-started
    if elapsed>MAX_DIAGNOSTIC_SECONDS: reason=reason or 'diagnostic-deadline'
    if len(results)!=len(PROVIDERS): reason=reason or 'provider-sequence-incomplete'
    return {'kind':'C2.2A-real-provider-lifecycle-diagnostic-not-formal-execution',
            'status':'PROVIDER-PROBE-PASS' if reason is None else 'STOPPED','reason':reason,
            'formal_gates':'NOT RUN','native_python':platform.python_version(),
            'elapsed_ms':round(elapsed*1000,3),'providers':results,
            'limitations':['host-only per-provider sample coverage; no whole snapshot, guest guard or continuous VRAM guard',
                           'NVIDIA free VRAM checked at start and end; no GPU compute workload',
                           'WSL host-context association and provider exact version inventory pending formal integration',
                           'shared OS services not attributed; sampling cannot prove absence of transient breaches']}


def seal_diagnostic(report,root):
    if shutil.disk_usage(Path.home()).free<MIN_DISK: raise ProbeStop('evidence-disk-reserve')
    root.mkdir(parents=True,exist_ok=True)
    run_id='c2-provider-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    folder=root/run_id;folder.mkdir()
    files=[HERE/'windows_provider_runner.py',HERE/'windows_job_monitor.py',HERE/'c2_monitor.py',ADAPTERS/'windows_inventory.ps1',ADAPTERS/'nvidia_adapter.py',ADAPTERS/'windows_adapter.py']
    manifest={'kind':report['kind'],'run_id':run_id,'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    hashes={}
    for name,obj in [('report.json',report),('manifest.json',manifest)]:
        data=(json.dumps(obj,indent=2,allow_nan=False)+'\n').encode()
        if len(data)>MIB: raise ProbeStop('evidence-file-cap')
        with (folder/name).open('xb') as handle: handle.write(data)
        hashes[name]=hashlib.sha256(data).hexdigest()
    ledger=''.join(f'{v}  {k}\n' for k,v in sorted(hashes.items()))
    with (folder/'SHA256SUMS').open('x',encoding='ascii') as f: f.write(ledger)
    if ledger!=(folder/'SHA256SUMS').read_text(encoding='ascii') or any(hashlib.sha256((folder/name).read_bytes()).hexdigest()!=v for name,v in hashes.items()):
        raise ProbeStop('evidence-integrity-failed')
    return run_id


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe',action='store_true',required=True)
    parser.add_argument('--backing-drive',required=True)
    args=parser.parse_args()
    if os.name!='nt' or os.environ.get('COMPUTERNAME','').upper()!='MAXIOMEN':
        print(json.dumps({'status':'STOPPED','reason':'native-validated-target-required','formal_gates':'NOT RUN'})); return 2
    report=diagnostic(args.backing_drive)
    try:
        run_id=seal_diagnostic(report,Path.home()/'AlbertIQ'/'evidence'/'EXP-002'/'c2-provider')
    except (OSError,ValueError,ProbeStop):
        report.update(status='STOPPED',reason='diagnostic-evidence-write-or-verification-failed')
        print(json.dumps(report,indent=2)); return 2
    print(json.dumps(report,indent=2,allow_nan=False))
    print('Evidence integrity: PASS'); print('Evidence run ID:',run_id)
    return 0 if report['status']=='PROVIDER-PROBE-PASS' else 1


if __name__=='__main__': sys.exit(main())
