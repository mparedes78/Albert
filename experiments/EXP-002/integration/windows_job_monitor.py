"""Native Windows C2.1 probe: OS job object and fixed synthetic sleep workers.
Run only with an already-installed native Windows Python; no build/install.
The job is created locally, children are assigned at creation, and only
this owned job is terminated. No formal inventory or provider is invoked.
"""
import argparse
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from c2_monitor import MIN_DISK, MIB, ProbeStop, run_probe

SIZE = C.c_size_t
PTR = C.c_void_p
DWORD = C.c_uint32
BOOL = C.c_int32
UINT = C.c_uint32
WORD = C.c_uint16
MAX_JOB_MEMBERS = 64
CREATE_SUSPENDED = 0x00000004
CREATE_NO_WINDOW = 0x08000000
EXTENDED_STARTUPINFO_PRESENT = 0x00080000
PROC_THREAD_ATTRIBUTE_JOB_LIST = 0x0002000D
PROC_THREAD_ATTRIBUTE_HANDLE_LIST = 0x00020002
STARTF_USESTDHANDLES = 0x00000100
KILL_ON_JOB_CLOSE = 0x00002000
WAIT_OBJECT_0 = 0


class BasicLimit(C.Structure):
    _fields_ = [('PerProcessUserTimeLimit', C.c_int64), ('PerJobUserTimeLimit', C.c_int64),
                ('LimitFlags', DWORD), ('MinimumWorkingSetSize', SIZE),
                ('MaximumWorkingSetSize', SIZE), ('ActiveProcessLimit', DWORD),
                ('Affinity', SIZE), ('PriorityClass', DWORD), ('SchedulingClass', DWORD)]


class IoCounters(C.Structure):
    _fields_ = [(name, C.c_uint64) for name in ('ReadOperationCount', 'WriteOperationCount',
                'OtherOperationCount', 'ReadTransferCount', 'WriteTransferCount', 'OtherTransferCount')]


class ExtendedLimit(C.Structure):
    _fields_ = [('BasicLimitInformation', BasicLimit), ('IoInfo', IoCounters),
                ('ProcessMemoryLimit', SIZE), ('JobMemoryLimit', SIZE),
                ('PeakProcessMemoryUsed', SIZE), ('PeakJobMemoryUsed', SIZE)]


class JobPids(C.Structure):
    _fields_ = [('NumberOfAssignedProcesses', DWORD), ('NumberOfProcessIdsInList', DWORD),
                ('ProcessIdList', SIZE * MAX_JOB_MEMBERS)]


class MemoryStatus(C.Structure):
    _fields_ = [('dwLength', DWORD), ('dwMemoryLoad', DWORD)] + [
        (name, C.c_uint64) for name in ('ullTotalPhys', 'ullAvailPhys', 'ullTotalPageFile',
        'ullAvailPageFile', 'ullTotalVirtual', 'ullAvailVirtual', 'ullAvailExtendedVirtual')]


class ProcessMemory(C.Structure):
    _fields_ = [('cb', DWORD), ('PageFaultCount', DWORD)] + [(name, SIZE) for name in (
        'PeakWorkingSetSize', 'WorkingSetSize', 'QuotaPeakPagedPoolUsage', 'QuotaPagedPoolUsage',
        'QuotaPeakNonPagedPoolUsage', 'QuotaNonPagedPoolUsage', 'PagefileUsage', 'PeakPagefileUsage')]


class StartupInfo(C.Structure):
    _fields_ = [('cb', DWORD), ('lpReserved', W.LPWSTR), ('lpDesktop', W.LPWSTR),
                ('lpTitle', W.LPWSTR)] + [(name, DWORD) for name in (
        'dwX','dwY','dwXSize','dwYSize','dwXCountChars','dwYCountChars','dwFillAttribute','dwFlags')] + [
        ('wShowWindow', WORD), ('cbReserved2', WORD), ('lpReserved2', PTR),
        ('hStdInput', W.HANDLE), ('hStdOutput', W.HANDLE), ('hStdError', W.HANDLE)]


class StartupInfoEx(C.Structure):
    _fields_ = [('StartupInfo', StartupInfo), ('lpAttributeList', PTR)]


class ProcessInfo(C.Structure):
    _fields_ = [('hProcess', W.HANDLE), ('hThread', W.HANDLE),
                ('dwProcessId', DWORD), ('dwThreadId', DWORD)]


def bind(dll, name, result, *args):
    fn = getattr(dll, name)
    fn.restype = result
    fn.argtypes = list(args)
    return fn


def checked(value):
    if not value:
        raise C.WinError(C.get_last_error())
    return value


class WindowsJob:
    def __init__(self, drive):
        if os.name != 'nt':
            raise ProbeStop('native-windows-python-required')
        if not re.fullmatch(r'[A-Z]:', drive):
            raise ProbeStop('invalid-backing-drive')
        self.drive = drive + '\\'
        self.job = None
        self.root = None
        k = C.WinDLL('kernel32', use_last_error=True)
        p = C.WinDLL('psapi', use_last_error=True)
        H, D, B = W.HANDLE, DWORD, BOOL
        self.create_job = bind(k,'CreateJobObjectW',H,PTR,W.LPCWSTR)
        self.set_info = bind(k,'SetInformationJobObject',B,H,C.c_int,PTR,D)
        self.query_job = bind(k,'QueryInformationJobObject',B,H,C.c_int,PTR,D,PTR)
        self.create_process = bind(k,'CreateProcessW',B,W.LPCWSTR,W.LPWSTR,PTR,PTR,B,D,PTR,W.LPCWSTR,PTR,C.POINTER(ProcessInfo))
        self.init_attributes = bind(k,'InitializeProcThreadAttributeList',B,PTR,D,D,C.POINTER(SIZE))
        self.update_attribute = bind(k,'UpdateProcThreadAttribute',B,PTR,D,SIZE,PTR,SIZE,PTR,PTR)
        self.delete_attributes = bind(k,'DeleteProcThreadAttributeList',None,PTR)
        self.resume = bind(k,'ResumeThread',D,H)
        self.terminate_process = bind(k,'TerminateProcess',B,H,UINT)
        self.terminate_job = bind(k,'TerminateJobObject',B,H,UINT)
        self.wait = bind(k,'WaitForSingleObject',D,H,D)
        self.get_exit_code = bind(k,'GetExitCodeProcess',B,H,C.POINTER(D))
        self.close_handle = bind(k,'CloseHandle',B,H)
        self.open_process = bind(k,'OpenProcess',H,D,B,D)
        self.in_job = bind(k,'IsProcessInJob',B,H,H,C.POINTER(B))
        self.current = bind(k,'GetCurrentProcess',H)
        self.memory = bind(k,'GlobalMemoryStatusEx',B,C.POINTER(MemoryStatus))
        self.process_memory = bind(p,'GetProcessMemoryInfo',B,H,C.POINTER(ProcessMemory),D)
        self.job = checked(self.create_job(None,None))
        try:
            limits = ExtendedLimit()
            limits.BasicLimitInformation.LimitFlags = KILL_ON_JOB_CLOSE
            checked(self.set_info(self.job,9,C.byref(limits),C.sizeof(limits)))
        except BaseException:
            self.close_handle(self.job)
            self.job = None
            raise

    def pids(self):
        data = JobPids()
        checked(self.query_job(self.job,3,C.byref(data),C.sizeof(data),None))
        n = data.NumberOfProcessIdsInList
        if n > MAX_JOB_MEMBERS or n != data.NumberOfAssignedProcesses:
            raise ProbeStop('incomplete-owned-process-list')
        ids = list(data.ProcessIdList[:n])
        if len(ids) != len(set(ids)) or any(not pid for pid in ids):
            raise ProbeStop('invalid-owned-process-list')
        return ids

    def rss(self, handle):
        info = ProcessMemory()
        info.cb = C.sizeof(info)
        checked(self.process_memory(handle,C.byref(info),C.sizeof(info)))
        return int(info.WorkingSetSize)

    def sample(self):
        stat = MemoryStatus()
        stat.dwLength = C.sizeof(stat)
        checked(self.memory(C.byref(stat)))
        ids = self.pids()
        total = self.rss(self.current())
        for pid in ids:
            try:
                handle = checked(self.open_process(0x1000 | 0x0010,False,pid))
            except OSError:
                if pid not in self.pids():
                    raise ProbeStop('job-membership-changed-during-sample') from None
                raise
            try:
                owned = BOOL()
                checked(self.in_job(handle,self.job,C.byref(owned)))
                if not owned.value:
                    raise ProbeStop('job-membership-unverified')
                total += self.rss(handle)
            finally:
                self.close_handle(handle)
        # A changing set is not a complete simultaneous sample. Retry is not
        # concealed: fail this diagnostic rather than silently undercounting.
        if set(ids) != set(self.pids()):
            # The dedicated fixture starts one descendant asynchronously. The
            # caller permits startup stabilization before its first sample.
            raise ProbeStop('job-membership-changed-during-sample')
        return {'available_ram_bytes':int(stat.ullAvailPhys),
                'free_disk_bytes':shutil.disk_usage(self.drive).free,
                'tree_rss_bytes':total,'active_job_processes':len(ids)}

    def launch(self):
        # Fixed synthetic child plus one descendant, no real provider or workload.
        worker = ('import subprocess,sys,time; '
                  'subprocess.Popen([sys.executable,"-I","-S","-c","import time; time.sleep(12)"], '
                  'creationflags=0x08000000); time.sleep(12)')
        argv = [sys.executable,'-I','-S','-c',worker]
        self.launch_command(argv,stabilization=0.15)

    def launch_command(self, argv, capture=None, stabilization=0.0):
        """Internal only: callers supply a fixed allowlisted executable and arguments."""
        if self.root is not None:
            raise ProbeStop('job-already-used')
        cmd = C.create_unicode_buffer(subprocess.list2cmdline(argv))
        # Windows 10+ supports assigning the job at process creation. This
        # avoids a suspended but uncontained child if the controller crashes.
        count = 2 if capture is not None else 1
        size = SIZE()
        self.init_attributes(None,count,0,C.byref(size))
        if not 0 < size.value <= 65536:
            raise ProbeStop('job-attribute-size-unavailable')
        buffer = C.create_string_buffer(size.value)
        attributes = C.cast(buffer,PTR)
        checked(self.init_attributes(attributes,count,0,C.byref(size)))
        handles = (W.HANDLE * 1)(self.job)
        startup = StartupInfoEx()
        startup.StartupInfo.cb = C.sizeof(startup)
        startup.lpAttributeList = attributes
        info = ProcessInfo()
        try:
            checked(self.update_attribute(attributes,0,PROC_THREAD_ATTRIBUTE_JOB_LIST,
                         C.byref(handles),C.sizeof(handles),None,None))
            if capture is not None:
                inherited = (W.HANDLE * 3)(*capture.child_handles)
                checked(self.update_attribute(attributes,0,PROC_THREAD_ATTRIBUTE_HANDLE_LIST,
                             C.byref(inherited),C.sizeof(inherited),None,None))
                startup.StartupInfo.dwFlags = STARTF_USESTDHANDLES
                startup.StartupInfo.hStdInput, startup.StartupInfo.hStdOutput, startup.StartupInfo.hStdError = capture.child_handles
            checked(self.create_process(argv[0],cmd,None,None,capture is not None,
                    CREATE_SUSPENDED | CREATE_NO_WINDOW | EXTENDED_STARTUPINFO_PRESENT,
                    None,None,C.byref(startup),C.byref(info)))
        finally:
            self.delete_attributes(attributes)
        self.root = info.hProcess
        try:
            owned = BOOL()
            if not self.in_job(info.hProcess,self.job,C.byref(owned)) or not owned.value:
                # Defensive: only terminate the new, still suspended process.
                checked(self.terminate_process(info.hProcess,1))
                if self.wait(info.hProcess,1000) != WAIT_OBJECT_0:
                    raise ProbeStop('unassigned-worker-cleanup-unverified')
                raise ProbeStop('creation-time-job-membership-unverified')
            if self.resume(info.hThread) == 0xFFFFFFFF:
                raise C.WinError(C.get_last_error())
            # This initial delay is part of the measured sample gap.
            if stabilization:
                time.sleep(stabilization)
        finally:
            self.close_handle(info.hThread)

    def exit_code(self):
        if self.root is None:
            raise ProbeStop('worker-not-launched')
        status = self.wait(self.root,0)
        if status == 0x102:
            return None
        if status != WAIT_OBJECT_0:
            raise ProbeStop('provider-root-wait-failed')
        code = DWORD()
        checked(self.get_exit_code(self.root,C.byref(code)))
        return code.value

    def cleanup(self):
        # The budget includes the termination request, root signalling, and
        # confirmation of an empty job. A zero-time wait can race with exit.
        deadline = time.monotonic()+2.0
        self.cleanup_detail = 'cleanup-started'
        try:
            if self.pids():
                checked(self.terminate_job(self.job,1))
            if self.root is not None:
                remaining_ms = max(0, int((deadline-time.monotonic())*1000))
                result = self.wait(self.root,remaining_ms)
                if result == 0x00000102:  # WAIT_TIMEOUT
                    self.cleanup_detail = 'root-wait-timeout'
                    return False
                if result != WAIT_OBJECT_0:
                    self.cleanup_detail = 'root-wait-failed'
                    if result == 0xFFFFFFFF:  # WAIT_FAILED
                        error = getattr(C,'get_last_error',lambda:0)()
                        self.cleanup_detail += ':winerror='+str(error)
                    return False
            while self.pids():
                remaining = deadline-time.monotonic()
                if remaining <= 0:
                    self.cleanup_detail = 'job-empty-wait-timeout'
                    return False
                time.sleep(min(0.025,remaining))
            if time.monotonic() > deadline:
                self.cleanup_detail = 'cleanup-deadline-exceeded'
                return False
            self.cleanup_detail = 'root-signaled-and-job-empty' if self.root is not None else 'job-empty-no-root-created'
            return True
        except OSError as exc:
            # Do not expose private paths, process IDs, or native error text.
            self.cleanup_detail = 'native-cleanup-error'
            error = getattr(exc,'winerror',None)
            if type(error) is int:
                self.cleanup_detail += ':winerror='+str(error)
            return False
        except ProbeStop as exc:
            self.cleanup_detail = 'cleanup-member-enumeration-failed:'+str(exc)
            return False

    def close(self):
        # KILL_ON_JOB_CLOSE is a fallback, not evidence that cleanup passed.
        if self.job:
            self.close_handle(self.job); self.job = None
        if self.root:
            self.close_handle(self.root); self.root = None


def seal_probe(root, report):
    """Create a private diagnostic ledger; never overwrite existing evidence."""
    if shutil.disk_usage(Path.home()).free < MIN_DISK:
        raise ProbeStop('evidence-disk-reserve')
    root.mkdir(parents=True,exist_ok=True)
    run_id = 'c2-monitor-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    folder = root/run_id
    folder.mkdir()
    manifest = {'kind':'C2.1-diagnostic-not-formal-execution','run_id':run_id,
                'source_hashes':{name:hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                                 for name in ('windows_job_monitor.py','c2_monitor.py')},
                'native_python':platform.python_version()}
    hashes = {}
    for name,obj in [('report.json',report),('manifest.json',manifest)]:
        payload = (json.dumps(obj,indent=2,allow_nan=False)+'\n').encode()
        if len(payload) > MIB:
            raise ProbeStop('evidence-file-cap')
        with (folder/name).open('xb') as f: f.write(payload)
        hashes[name] = hashlib.sha256(payload).hexdigest()
    with (folder/'SHA256SUMS').open('x',encoding='ascii') as f:
        f.write(''.join(f'{digest}  {name}\n' for name,digest in sorted(hashes.items())))
    ledger = (folder/'SHA256SUMS').read_text(encoding='ascii')
    if ledger != ''.join(f'{digest}  {name}\n' for name,digest in sorted(hashes.items())):
        raise ProbeStop('evidence-ledger-mismatch')
    if any(hashlib.sha256((folder/name).read_bytes()).hexdigest()!=digest for name,digest in hashes.items()):
        raise ProbeStop('evidence-integrity-failed')
    return run_id


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe',action='store_true',required=True)
    parser.add_argument('--backing-drive',required=True)
    args = parser.parse_args()
    if os.name != 'nt' or os.environ.get('COMPUTERNAME','').upper() != 'MAXIOMEN':
        print(json.dumps({'status':'STOPPED','reason':'native-validated-target-required','formal_gates':'NOT RUN'}))
        return 2
    backend = None
    try:
        backend = WindowsJob(args.backing_drive)
        report = run_probe(backend)
    except (ProbeStop,OSError,ValueError,RuntimeError) as exc:
        report = {'status':'STOPPED','reason':str(exc) if isinstance(exc,ProbeStop) else 'native-job-initialization-failed','formal_gates':'NOT RUN'}
    finally:
        if backend is not None:
            backend.close()
    report.update({'native_python':platform.python_version(),'ram_semantics':'GlobalMemoryStatusEx.ullAvailPhys',
                   'rss_semantics':'sampled monitor plus owned job members working-set sum',
                   'limitations':['synthetic worker only; no formal provider execution',
                                  'guest and VRAM continuous guards not exercised',
                                  'shared OS services and detached external work not attributed',
                                  'sampled measurements are not continuous proof']})
    try:
        run_id = seal_probe(Path.home()/'AlbertIQ'/'evidence'/'EXP-002'/'c2-monitor',report)
    except (OSError,ValueError,ProbeStop):
        report.update(status='STOPPED',reason='diagnostic-evidence-write-or-verification-failed')
        print(json.dumps(report,indent=2,allow_nan=False))
        return 2
    print(json.dumps(report,indent=2,allow_nan=False))
    print('Evidence integrity: PASS')
    print('Evidence run ID:',run_id)
    return 0 if report['status']=='MONITOR-PROBE-PASS' else 1


if __name__=='__main__':
    sys.exit(main())
