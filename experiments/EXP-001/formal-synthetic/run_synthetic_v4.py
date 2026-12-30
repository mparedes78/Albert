#!/usr/bin/env python3
"""EXP-001 synthetic benchmark rounds; standard library only."""
import argparse, base64, csv, datetime as dt, hashlib, json, math, os
from pathlib import Path
import queue, re, shutil, signal, statistics, subprocess, threading, time

ROOT = Path.home() / "AlbertIQ"
ART = ROOT / "experiments/EXP-001/artifacts"
BIN = ART / "runtime/llama-b13368"
MODEL = ART / "Qwen3-4B-Q4_K_M.gguf"
SHA = {
    MODEL: "7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5",
    BIN/"llama-bench": "829f644996dd2f7728d483fb5a456ea14038fe0c45cb68917a6356d92a3fad9d",
    BIN/"libggml-cpu-alderlake.so": "063635adf9a804ec8384a503579ead8db6481d40e3618100219998893865dde1",
    BIN/"libggml-cuda.so": "66b124ac02b624faf7890b25c7dba70783aa25676f896b1531c98b438fdc8291",
    BIN/"llama-server": "271621eccffd1f5077b579eec0999b26cf3e737c03ca9aae07f010aa5385f8e1",
}
ENV = dict(os.environ, GOMP_SPINCOUNT="0", LD_LIBRARY_PATH=f"{BIN}:{BIN.parent/'cudart-llama-b13368-bin-ubuntu-cuda-12.8-x64'}:/usr/lib/wsl/lib")
ROUNDS = {1: ("cpu","gpu","hybrid"), 2: ("gpu","hybrid","cpu"), 3: ("hybrid","cpu","gpu")}
MIB = 1024**2
PS = r"""
$ErrorActionPreference = "Stop"
$n = (Get-Command nvidia-smi.exe -ErrorAction Stop).Source
$thermalArgs = "--query-gpu=clocks_event_reasons.hw_thermal_slowdown,clocks_event_reasons.sw_thermal_slowdown"
$thermalSupported = $false
try {
  $null = & $n $thermalArgs "--format=csv,noheader,nounits" 2>$null
  $thermalSupported = ($LASTEXITCODE -eq 0)
} catch { $thermalSupported = $false }
while ($true) {
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $m = Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
  $a = @(Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUAdapterMemory)
  if ($a.Count -eq 0) { throw "Missing shared memory counters" }
  $procNames = @{}
  Get-Process -ErrorAction SilentlyContinue | ForEach-Object { $procNames[[int]$_.Id] = $_.ProcessName }
  $gpuMem = @(Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUProcessMemory)
  if ($gpuMem.Count -eq 0) { throw "Missing process GPU counters" }
  $gpuProcesses = @(foreach ($entry in $gpuMem) {
    if ($entry.Name -match "^pid_(\d+)_") {
      $gpuPid = [int]$Matches[1]
      [PSCustomObject]@{
        pid = $gpuPid
        name = [string]$procNames[$gpuPid]
        instance = [string]$entry.Name
        shared_bytes = [int64]$entry.SharedUsage
        dedicated_bytes = [int64]$entry.DedicatedUsage
      }
    }
  })
  if ($gpuProcesses.Count -eq 0) { throw "Missing process GPU identities" }
  $gpu = @(& $n "--query-gpu=memory.total,memory.used,memory.free,temperature.gpu,utilization.gpu,power.draw,clocks.sm" "--format=csv,noheader,nounits")
  if ($LASTEXITCODE -ne 0 -or $gpu.Count -ne 1) { throw "GPU telemetry unavailable or ambiguous" }
  $thermal = $null
  if ($thermalSupported) {
    try {
      $v = @(& $n $thermalArgs "--format=csv,noheader,nounits" 2>$null)
      if ($LASTEXITCODE -eq 0 -and $v.Count -eq 1) { $thermal = [string]$v[0] }
    } catch { $thermal = $null }
  }
  [PSCustomObject]@{
    utc = [DateTime]::UtcNow.ToString("o")
    ram_mib = [int64]$m.AvailableMBytes
    pages_in = [int64]$m.PagesInputPersec
    pages_out = [int64]$m.PagesOutputPersec
    shared_bytes = [int64](($a | Measure-Object -Property SharedUsage -Sum).Sum)
    gpu = [string]$gpu[0]
    thermal = $thermal
    gpu_processes = $gpuProcesses
    disk_bytes = [int64](Get-PSDrive -Name C -PSProvider FileSystem).Free
  } | ConvertTo-Json -Compress -Depth 5
  $delay = [Math]::Max(0,1000-$sw.ElapsedMilliseconds)
  Start-Sleep -Milliseconds $delay
}
"""

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def digest(p):
    with p.open("rb") as f: return hashlib.file_digest(f, "sha256").hexdigest()

def dump(p, data):
    p.write_text(json.dumps(data, indent=2, allow_nan=False)+"\n")

def guest(pid=None):
    values = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        k, _, v = line.partition(":")
        if k in ("MemAvailable","SwapTotal","SwapFree"): values[k] = int(v.split()[0])
    values["swap_used_kib"] = values["SwapTotal"]-values["SwapFree"]
    values["disk_free_bytes"] = shutil.disk_usage(ART).free
    values["rss_kib"] = None
    if pid:
        try:
            m = re.search(r"^VmRSS:\s+(\d+)", Path(f"/proc/{pid}/status").read_text(), re.M)
            if m: values["rss_kib"] = int(m[1])
        except FileNotFoundError: pass
    return values

def finite(v):
    try:
        x = float(v); return x if math.isfinite(x) else None
    except (ValueError, TypeError): return None

def normalize_host(h):
    vals = [finite(v.strip()) for v in next(csv.reader([h.pop("gpu")]))]
    if len(vals) != 7 or any(v is None for v in vals[:3]): raise ValueError("Missing critical GPU counters")
    h.update(dict(zip(("vram_total","vram_used","vram_free","temp_c","gpu_util","power_w","clock_mhz"), vals)))
    return h

def thermal_active(value):
    if not isinstance(value,str):
        raise ValueError("Unknown thermal state")
    states=[v.strip().casefold() for v in value.split(",")]
    if len(states)!=2 or any(v not in ("active","not active") for v in states):
        raise ValueError(f"Unknown thermal state: {value}")
    return "active" in states

def process_shared(h):
    rows=h.get("gpu_processes")
    if not isinstance(rows,list) or not rows:
        raise ValueError("Missing per-process shared GPU counters")
    # Different adapter-instance counters can overlap; do not treat their sum
    # as physical dedicated VRAM or use it for the physical budget.
    result={}
    for r in rows:
        pid=int(r["pid"]); name=str(r.get("name") or "").casefold()
        instance=str(r["instance"])
        shared=int(r["shared_bytes"])
        if pid<0 or shared<0 or not instance: raise ValueError("Invalid process GPU counter")
        key=f"{pid}|{name}|{instance}"
        result[key]=max(result.get(key,0),shared)
    return result

def shared_assessment(h,base,mode="cpu"):
    delta=max(0,h["shared_bytes"]-base["shared"])
    current=process_shared(h)
    changes=[]
    for key,amount in current.items():
        growth=amount-base["process_shared"].get(key,0)
        if growth<=0: continue
        name=key.split("|",2)[1]
        direct=name in ("llama-bench","llama-bench.exe")
        proxy=bool(re.fullmatch(r"(?:vmmem(?:wsl)?|wsl(?:host|service|relay)?|vmcompute|vmwp)(?:\.exe)?",name))
        changes.append({"key":key,"growth_bytes":growth,"direct":direct,"wsl_candidate":proxy})
    changes.sort(key=lambda x:x["growth_bytes"],reverse=True)
    # Windows PID identity here is a screening signal, not Linux-process attribution.
    direct=any(c["direct"] for c in changes)
    proxy_peak=max((c["growth_bytes"] for c in changes if c["wsl_candidate"]),default=0)
    direct_peak=max((c["growth_bytes"] for c in changes if c["direct"]),default=0)
    if mode=="cpu":
        stop=direct or proxy_peak>16*MIB or (delta>16*MIB and proxy_peak>0)
        budget=None  # CPU retains v3 attribution screening, not a global allocation allowance.
    elif mode in ("gpu","hybrid"):
        budget=256
        stop=max(delta,proxy_peak,direct_peak)>budget*MIB
    else:
        raise ValueError("Unknown placement mode")
    return {"global_delta_bytes":delta,"screen_exceeded":delta>16*MIB,
            "proxy_peak_delta_bytes":proxy_peak,"direct_peak_delta_bytes":direct_peak,
            "shared_budget_mib":budget,"stop":stop,
            "review_required":bool(delta or proxy_peak or direct),
            "changes":changes}

class Monitor:
    def __init__(self, folder):
        self.q = queue.Queue()
        self.err = (folder/"monitor-stderr.log").open("w")
        self.log = (folder/"telemetry.jsonl").open("w")
        enc = base64.b64encode(PS.encode("utf-16-le")).decode()
        self.p = subprocess.Popen(["powershell.exe","-NoProfile","-NonInteractive","-EncodedCommand",enc],
                                  stdout=subprocess.PIPE, stderr=self.err, text=True, encoding="utf-8", errors="replace")
        self.thread = threading.Thread(target=self.read, daemon=True)
        self.thread.start()
    def read(self):
        try:
            for line in self.p.stdout:
                self.q.put((time.monotonic(),normalize_host(json.loads(line))))
        except Exception as e: self.q.put(e)
        finally: self.q.put(RuntimeError("Host monitor ended"))
    def sample(self, pid=None):
        try: item = self.q.get(timeout=4)
        except queue.Empty: raise RuntimeError("Host telemetry timeout")
        if isinstance(item, Exception): raise item
        t,h = item
        if time.monotonic()-t>3: raise RuntimeError("Stale host telemetry")
        h["thermal_active"]=thermal_active(h.get("thermal"))
        process_shared(h)
        s = {"utc":utc(),"monotonic":t,"host":h,"guest":guest(pid)}
        self.log.write(json.dumps(s, allow_nan=False)+"\n"); self.log.flush()
        if h["ram_mib"]<4096 or h["vram_free"]<1024 or s["guest"]["MemAvailable"]<2*1024**2:
            raise RuntimeError("Memory reserve breached")
        if min(h["disk_bytes"],s["guest"]["disk_free_bytes"])<10*1024**3:
            raise RuntimeError("Disk reserve breached")
        if s["guest"]["swap_used_kib"]>0: raise RuntimeError("Guest swap in use")
        if h["temp_c"] is None: raise RuntimeError("GPU temperature unavailable")
        return s
    def close(self):
        self.p.terminate()
        try: self.p.wait(timeout=5)
        except subprocess.TimeoutExpired: self.p.kill(); self.p.wait()
        self.thread.join(timeout=1); self.err.close(); self.log.close()

def idle(mon, target=None):
    start=time.monotonic(); samples=[]
    while time.monotonic()-start<120:
        s=mon.sample()
        if s["host"]["thermal_active"]: samples=[]; continue
        if target is not None and abs(s["host"]["temp_c"]-target)>5: samples=[]; continue
        if samples and s["monotonic"]-samples[-1]["monotonic"]>3: samples=[]
        samples.append(s)
        if samples[-1]["monotonic"]-samples[0]["monotonic"]>=10 and len(samples)>=9:
            h=[x["host"] for x in samples]
            process_max={}
            for x in h:
                for key,amount in process_shared(x).items():
                    process_max[key]=max(process_max.get(key,0),amount)
            return {"temp":statistics.median(x["temp_c"] for x in h),
                    "free":min(x["vram_free"] for x in h),"used":min(x["vram_used"] for x in h),
                    "shared":max(x["shared_bytes"] for x in h),"ram":min(x["ram_mib"] for x in h),
                    "samples":len(samples),"process_shared":process_max}
    raise RuntimeError("Comparable idle state not reached")

def command(mode, count):
    args=[str(BIN/"llama-bench"),"-m",str(MODEL),"-t","4","--poll","0","-b","512","-ub","128",
          "-ctk","f16","-ctv","f16","-fa","off","-sm","layer","-p","512","-n","128","-pg","512,128",
          "-r",str(count),"-o","jsonl","--verbose","--progress"]
    if mode=="cpu": return args+["-dev","none","-ngl","0","-nkvo","1","-nopo","1"]
    return args+["-dev","CUDA0","-ngl","99" if mode=="gpu" else "19","-nkvo","0","-nopo","0"]

def parse_rows(path, mode, count):
    expected={(512,0),(0,128),(512,128)}; out={}
    for line in path.read_text().splitlines():
        if not line.strip(): continue
        r=json.loads(line); k=(r["n_prompt"],r["n_gen"])
        if k not in expected or k in out: raise ValueError(f"Unexpected workload {k}")
        if (r["build_commit"],r["build_number"],r["n_threads"],r["n_gpu_layers"]) != ("7b923e60a",13368,4,{"cpu":0,"gpu":99,"hybrid":19}[mode]):
            raise ValueError("Configuration mismatch")
        rates=r["samples_ts"]
        if len(rates)!=count or any(finite(x) is None or float(x)<=0 for x in rates): raise ValueError("Invalid samples")
        out[k]=[float(x) for x in rates]
    if set(out)!=expected: raise ValueError("Incomplete workload matrix")
    return {f"pp{k[0]}_tg{k[1]}":v for k,v in out.items()}

def placement(log,mode):
    if mode=="cpu":
        return bool(re.search(r"offloaded 0/\d+ layers",log)) and not re.search(r"CUDA0\s+(?:model|KV|compute) buffer size",log)
    total=re.findall(r"offloaded (\d+)/(\d+) layers",log)
    if not total: return False
    a,b=map(int,total[-1])
    if mode=="gpu": return a==b and a>0 and "CUDA0" in log
    return a==19 and b>19 and "offloading 18 repeating layers" in log and "CPU" in log and "CUDA0" in log

def terminate(p):
    if p.poll() is None:
        os.killpg(p.pid,signal.SIGTERM)
        try: p.wait(timeout=5)
        except subprocess.TimeoutExpired: os.killpg(p.pid,signal.SIGKILL); p.wait()

def run_mode(folder, mode, count, target):
    folder.mkdir(); mon=Monitor(folder); proc=None; shared_log=None; status={"mode":mode,"status":"BLOCKED","start_utc":utc()}
    try:
        base=idle(mon,target); status["baseline"]=base
        review={"global_peak_delta_bytes":0,"proxy_peak_delta_bytes":0,
                "screened_samples":0,"review_required":False,"shared_budget_mib":256 if mode in ("gpu","hybrid") else None,"attribution_limit":"Windows process counters cannot prove Linux-process attribution"}
        status["shared_attribution"]=review
        shared_log=(folder/"shared-attribution.jsonl").open("w")
        args=command(mode,count); status["command"]=args
        dump(folder/"command.json",{"args":args,"GOMP_SPINCOUNT":"0","LD_LIBRARY_PATH":ENV["LD_LIBRARY_PATH"]})
        thermal_since=paging_since=None; prev=None; start=time.monotonic()
        with (folder/"stdout.jsonl").open("w") as out, (folder/"stderr.log").open("w") as err:
            proc=subprocess.Popen(args,cwd=BIN,env=ENV,stdout=out,stderr=err,start_new_session=True)
            while proc.poll() is None:
                if time.monotonic()-start>600: raise TimeoutError("600 s invocation limit")
                s=mon.sample(proc.pid); h=s["host"]; t=s["monotonic"]
                if prev is not None and t-prev>3: raise RuntimeError("Telemetry gap >3s")
                prev=t
                if h["vram_used"]-base["used"]>min(5120,base["free"]-1024): raise RuntimeError("VRAM delta limit")
                assessment=shared_assessment(h,base,mode)
                review["global_peak_delta_bytes"]=max(review["global_peak_delta_bytes"],assessment["global_delta_bytes"])
                review["proxy_peak_delta_bytes"]=max(review["proxy_peak_delta_bytes"],assessment["proxy_peak_delta_bytes"])
                review["screened_samples"]+=int(assessment["screen_exceeded"])
                review["review_required"]|=assessment["review_required"]
                if assessment["review_required"] or assessment["stop"]:
                    shared_log.write(json.dumps({"utc":s["utc"],**assessment})+"\n"); shared_log.flush()
                if assessment["stop"]: raise RuntimeError("Shared GPU memory policy exceeded; review required")
                if sum((h["pages_in"],h["pages_out"]))>0 and h["ram_mib"]<base["ram"]:
                    paging_since=t if paging_since is None else paging_since
                    if t-paging_since>=10: raise RuntimeError("Sustained paging with falling RAM")
                else: paging_since=None
                if h["thermal_active"]:
                    thermal_since=t if thermal_since is None else thermal_since
                    if t-thermal_since>=10: raise RuntimeError("Sustained thermal slowdown")
                else: thermal_since=None
                if sum(f.stat().st_size for f in folder.iterdir() if f.is_file())>25*MIB: raise RuntimeError("Per-mode evidence budget")
            status["exit_code"]=proc.wait()
        if status["exit_code"]: raise RuntimeError("Benchmark nonzero exit")
        status["rates"]=parse_rows(folder/"stdout.jsonl",mode,count)
        status["placement_log_check"]=placement((folder/"stderr.log").read_text(),mode)
        status["status"]="COLLECTED" if status["placement_log_check"] else "REVIEW_PLACEMENT"
        return status
    except BaseException as e:
        status["error"]=f"{type(e).__name__}: {e}"; status["status"]="STOPPED"
        raise
    finally:
        if proc is not None:
            terminate(proc); status["exit_code"]=proc.returncode
        if shared_log is not None: shared_log.close()
        mon.close(); status["end_utc"]=utc(); dump(folder/"status.json",status)

def freeze(folder):
    identities={}
    for p,want in SHA.items():
        got=digest(p)
        if got!=want: raise RuntimeError(f"Hash mismatch: {p.name}")
        identities[str(p)]=got
    dependencies={}
    for p in (BIN/"llama-bench", BIN/"libggml-cpu-alderlake.so", BIN/"libggml-cuda.so", BIN/"llama-server"):
        result=subprocess.run(["ldd",str(p)],env=ENV,text=True,capture_output=True,check=True,timeout=30)
        if "not found" in result.stdout: raise RuntimeError(f"Unresolved dependency: {p.name}")
        dependencies[p.name]=result.stdout
    helptext=subprocess.run([str(BIN/"llama-bench"),"--help"],cwd=BIN,env=ENV,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=30,check=True).stdout
    for option in ("--n-gpu-layers","--flash-attn","--output","--no-kv-offload","--no-op-offload","--device"):
        if option not in helptext: raise RuntimeError(f"Missing flag {option}")
    (folder/"bench-help.txt").write_text(helptext)
    dump(folder/"manifest.json",{"utc":utc(),"artifacts":identities,"ldd":dependencies,"script_sha256":digest(Path(__file__)),
         "note":"Partial freeze; upstream archive provenance and transitive dependency hashes still require review."})

def seal(folder):
    lines=[]
    for p in sorted(folder.rglob("*")):
        if p.is_file() and p.name!="SHA256SUMS": lines.append(f"{digest(p)}  {p.relative_to(folder)}")
    (folder/"SHA256SUMS").write_text("\n".join(lines)+"\n")

def verify_seal(folder):
    ledger=folder/"SHA256SUMS"
    listed=set()
    for line in ledger.read_text().splitlines():
        expected,rel=line.split("  ",1)
        p=folder/rel
        if not re.fullmatch(r"[a-f0-9]{64}",expected) or not p.resolve().is_relative_to(folder.resolve()):
            raise ValueError("Unsafe or invalid source ledger entry")
        if rel in listed or not p.is_file() or digest(p)!=expected:
            raise ValueError(f"Source integrity mismatch: {rel}")
        listed.add(rel)
    actual={str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file() and p.name!="SHA256SUMS"}
    if not listed or listed!=actual: raise ValueError("Source ledger coverage mismatch")
    return digest(ledger)

def reuse_cpu(folder):
    seal_sha=verify_seal(folder)
    manifest=json.loads((folder/"manifest.json").read_text())
    if manifest["artifacts"]!={str(p):v for p,v in SHA.items()}:
        raise ValueError("Source artifacts do not match current frozen identities")
    cpu=folder/"cpu"
    status=json.loads((cpu/"status.json").read_text())
    if status.get("status")!="COLLECTED" or status.get("exit_code")!=0 or status.get("mode")!="cpu":
        raise ValueError("Source CPU run was not collected")
    profile=json.loads((cpu/"command.json").read_text())
    if profile["args"]!=command("cpu",2) or profile["GOMP_SPINCOUNT"]!="0" or profile["LD_LIBRARY_PATH"]!=ENV["LD_LIBRARY_PATH"]:
        raise ValueError("Source CPU profile mismatch")
    rates=parse_rows(cpu/"stdout.jsonl","cpu",2)
    if rates!=status.get("rates") or not placement((cpu/"stderr.log").read_text(),"cpu"):
        raise ValueError("Source CPU result/placement mismatch")
    status["reuse"]={"source_round":str(folder),"source_ledger_sha256":seal_sha,
                     "source_status_sha256":digest(cpu/"status.json"),
                     "note":"Preserved CPU measurements from interrupted v3 round; segmented round and intervening policy change require review"}
    return status

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--session",required=True)
    mode=ap.add_mutually_exclusive_group(required=True); mode.add_argument("--check",action="store_true"); mode.add_argument("--round",type=int,choices=(1,2,3))
    ap.add_argument("--confirm-preconditions",action="store_true")
    ap.add_argument("--resume-cpu-from",help="Reuse verified CPU results from an interrupted round 1 session")
    a=ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",a.session): ap.error("Invalid session ID")
    if a.round and not a.confirm_preconditions: ap.error("Confirm AC, Performance, idle host, thermal state and approved profile")
    if a.resume_cpu_from:
        if a.round!=1 or a.resume_cpu_from==a.session or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",a.resume_cpu_from):
            ap.error("--resume-cpu-from requires round 1 and a different valid source session")
    evidence_root=ROOT/"evidence/EXP-001/formal-synthetic"
    session=evidence_root/a.session
    if a.round:
        check=session/"check/status.json"
        if not check.is_file() or json.loads(check.read_text()).get("status")!="READY": ap.error("First complete --check")
    if a.round and a.round>1:
        p=session/f"round-{a.round-1}"/"status.json"
        if not p.is_file() or json.loads(p.read_text()).get("status")!="COLLECTED": ap.error("Previous round requires review")
    folder=session/("check" if a.check else f"round-{a.round}")
    folder.mkdir(parents=True,exist_ok=False)
    status={"status":"STOPPED","start_utc":utc()}
    print("Evidence:",folder,flush=True)
    try:
        freeze(folder)
        if a.check:
            mon=Monitor(folder)
            try: status["idle"]=idle(mon)
            finally: mon.close()
            status["status"]="READY"
            brief={k:v for k,v in status["idle"].items() if k!="process_shared"}
            print("Telemetry preflight READY:",brief,"GPU counter instances:",len(status["idle"]["process_shared"]),flush=True)
        else:
            count={1:2,2:2,3:1}[a.round]; target=None; results=[]
            status["results"]=results
            if a.round>1:
                target=json.loads((session/"round-1/status.json").read_text())["results"][0]["baseline"]["temp"]
            plan=ROUNDS[a.round]
            if a.resume_cpu_from:
                prior=reuse_cpu(evidence_root/a.resume_cpu_from/"round-1")
                results.append(prior)
                status["reused_cpu"]=prior["reuse"]
                dump(folder/"reused-cpu.json",prior)
                target=prior["baseline"]["temp"]
                plan=("gpu","hybrid")
                print("Verified/reused CPU:",prior["rates"],flush=True)
            for m in plan:
                if sum(f.stat().st_size for f in evidence_root.rglob("*") if f.is_file())>225*MIB: raise RuntimeError("Formal evidence budget")
                started=time.monotonic()
                print("Starting",m,"samples per workload:",count,flush=True)
                r=run_mode(folder/m,m,count,target); results.append(r)
                print(m,r["status"],r.get("rates"),"elapsed seconds:",round(time.monotonic()-started,1),flush=True)
                if r["status"]!="COLLECTED": raise RuntimeError("Placement review required; no automatic retry")
                if target is None: target=r["baseline"]["temp"]
            status.update(status="COLLECTED",results=results)
    except BaseException as e:
        status["error"]=f"{type(e).__name__}: {e}"; print("STOPPED:",status["error"],flush=True)
    finally:
        status["end_utc"]=utc(); dump(folder/"status.json",status); seal(folder)
        print("Evidence:",folder,flush=True)
    return 0 if status["status"] in ("READY","COLLECTED") else 1

if __name__=="__main__": raise SystemExit(main())
