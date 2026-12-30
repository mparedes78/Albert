"""WSL driver NVML read-only guard. No install, no model or compute context."""
import ctypes as C
from datetime import datetime,timezone
from pathlib import Path
import re
import time
from c2_monitor import MIB,MAX_GAP,ProbeStop
import nvidia_adapter as nvidia

GPU_RESERVE=1024*MIB
TARGET_GAP=.25

def bind(dll,name,result,*args):
    fn=getattr(dll,name);fn.restype=result;fn.argtypes=list(args);return fn

def utc(): return datetime.now(timezone.utc).isoformat(timespec='microseconds')


class NvmlMemory(C.Structure):
    _fields_=[('total',C.c_uint64),('free',C.c_uint64),('used',C.c_uint64)]


class NvmlGuard:
    """Existing driver NVML library; no CUDA/model context or install."""
    def __init__(self):
        path=Path('/usr/lib/wsl/lib/libnvidia-ml.so.1')
        if not path.is_file(): raise ProbeStop('installed-wsl-nvml-not-found')
        self.lib=C.CDLL(str(path))  # NVML's C API uses cdecl.
        self.shutdown=bind(self.lib,'nvmlShutdown',C.c_int)
        self.count=bind(self.lib,'nvmlDeviceGetCount_v2',C.c_int,C.POINTER(C.c_uint))
        self.handle_at=bind(self.lib,'nvmlDeviceGetHandleByIndex_v2',C.c_int,C.c_uint,C.POINTER(C.c_void_p))
        self.uuid=bind(self.lib,'nvmlDeviceGetUUID',C.c_int,C.c_void_p,C.POINTER(C.c_char),C.c_uint)
        self.memory=bind(self.lib,'nvmlDeviceGetMemoryInfo',C.c_int,C.c_void_p,C.POINTER(NvmlMemory))
        self.version=bind(self.lib,'nvmlSystemGetNVMLVersion',C.c_int,C.POINTER(C.c_char),C.c_uint)
        self.active=False
        self.check(bind(self.lib,'nvmlInit_v2',C.c_int)(),'init');self.active=True
        try:
            count=self.device_count()
            if not 1<=count<=64: raise ProbeStop('nvml-device-count-invalid')
            self.devices={}
            for idx in range(count):
                handle=C.c_void_p();self.check(self.handle_at(idx,C.byref(handle)),'device-handle')
                buf=C.create_string_buffer(96);self.check(self.uuid(handle,buf,len(buf)),'uuid')
                raw_ident=buf.value.decode('ascii')
                ident=raw_ident.lower()
                if not nvidia.UUID.fullmatch(raw_ident) or ident in self.devices:
                    raise ProbeStop('nvml-identity-invalid')
                self.devices[ident]=handle
            v=C.create_string_buffer(96);self.check(self.version(v,len(v)),'version')
            self.provider_version=v.value.decode('ascii')
            if not re.fullmatch(r'[A-Za-z0-9._ -]{1,95}',self.provider_version): raise ProbeStop('nvml-version-invalid')
        except BaseException:
            self.close();raise

    @staticmethod
    def check(code,operation):
        if code!=0: raise ProbeStop('nvml-'+operation+'-error:'+str(code))

    def device_count(self):
        count=C.c_uint();self.check(self.count(C.byref(count)),'device-count');return count.value

    def sample(self):
        if self.device_count()!=len(self.devices): raise ProbeStop('nvml-device-count-changed')
        values={}
        for ident,handle in self.devices.items():
            counter=NvmlMemory();self.check(self.memory(handle,C.byref(counter)),'memory')
            if not counter.total or counter.free>counter.total:
                raise ProbeStop('nvml-memory-invalid')
            # Only total and free are used. Do not infer used memory under WDDM.
            if counter.free<GPU_RESERVE: raise ProbeStop('nvml-dedicated-vram-reserve')
            values[ident]=(int(counter.total),int(counter.free))
        return values

    def close(self):
        if self.active:
            self.active=False;self.check(self.shutdown(),'shutdown')


class GpuGuard:
    """Sample the already mapped WSL view and reconcile with both CLI views."""
    def __init__(self,nvml,clock=time.monotonic):
        self.nvml=nvml;self.clock=clock;self.last=None;self.first_utc=None;self.last_utc=None
        self.count=0;self.max_gap=0.;self.minimum=None;self.totals=None;self.comparisons={}
    def sample(self,force=False):
        if not force and self.last is not None and self.clock()-self.last<TARGET_GAP: return
        values=self.nvml.sample();now=self.clock()
        totals={k:v[0] for k,v in values.items()}
        if not totals or (self.totals is not None and self.totals!=totals): raise ProbeStop('nvml-capacity-or-identity-changed')
        self.totals=totals
        # The binding enforces reserve, but repeat it here for independent testability.
        minimum=min(v[1] for v in values.values())
        self.minimum=minimum if self.minimum is None else min(self.minimum,minimum)
        if minimum<GPU_RESERVE: raise ProbeStop('nvml-dedicated-vram-reserve')
        if self.last is not None:
            gap=now-self.last;self.max_gap=max(self.max_gap,gap)
            if gap>MAX_GAP: raise ProbeStop('wsl-nvml-sample-gap-exceeded')
        else: self.first_utc=utc()
        self.last=now;self.last_utc=utc();self.count+=1
    def reconcile(self,source,rows):
        if source not in ('host-initial','host-post','guest'): raise ProbeStop('nvml-comparison-source-invalid')
        totals={r['uuid'].lower():nvidia.numeric(r['memory.total'],MIB).value for r in rows}
        if len(totals)!=len(rows) or set(totals)!=set(self.totals or {}):
            self.comparisons[source]={'status':'identity-mismatch'}
            raise ProbeStop('nvml-nvidia-identity-mismatch')
        same=all(totals[k] is not None and self.totals[k]//MIB*MIB==totals[k] for k in totals)
        self.comparisons[source]={'status':'consistent-floor-mib' if same else 'capacity-semantics-review',
            'nvml_floor_mib':sorted(v//MIB for v in self.totals.values()),'nvidia_mib':sorted(v//MIB for v in totals.values() if v is not None)}
        if not same: raise ProbeStop('nvml-nvidia-capacity-semantics-review-required')
    def report(self):
        return {'first_sample_utc':self.first_utc,'last_sample_utc':self.last_utc,'sample_count':self.count,
                'max_sample_gap_ms':round(self.max_gap*1000,3),'minimum_dedicated_vram_free_bytes':self.minimum,
                'gpu_guard':'WSL NVML nvmlDeviceGetMemoryInfo v1','nvml_version':self.nvml.provider_version,
                'identity_capacity_comparisons':self.comparisons}
