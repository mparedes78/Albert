"""EXP-002 integration and target readiness. No formal three-round execution yet."""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from datetime import timedelta
from importlib.metadata import version
from pathlib import Path
from dataclasses import replace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "adapters"), str(HERE.parent / "contract")]
import native_sources as native
import linux_adapter as linux
import windows_adapter as windows
import nvidia_adapter as nvidia
from discovery import Probe, Fragment, Field, utcnow, stamp
from validate_snapshot import validate
from bounded import bounded_command, GuardStop, process_tree_rss

MIB = 2**20
GIB = 2**30
MIN_RAM_HOST = 4096*MIB
MIN_RAM_GUEST = 2048*MIB
MIN_DISK = 10*GIB
MIN_VRAM = 1024*MIB
MAX_RSS = 128*MIB


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def serializable(fragment):
    return (fragment.entities, fragment.providers, fragment.observations)


def assemble(win, guest, hg, gg, confirmed, snapshot_id, start, end):
    gg_entities, findings = nvidia.reconcile(hg, gg, confirmed)
    groups = [win, guest, hg, replace(gg, entities=gg_entities)]
    snap = {
        "schema_version":"0.1.0-draft", "snapshot_id":snapshot_id,
        "node_id":"research-node-001", "execution_context_id":"guest-001",
        "collection_started_at":stamp(start), "collection_finished_at":stamp(end),
        "entities":[e for f in groups for e in f.entities],
        "providers":[p for f in groups for p in f.providers],
        "observations":[o for f in groups for o in f.observations],
        "extensions":{"albertiq.readiness_preview":True},
    }
    # Phase A extension syntax does not permit underscores in the namespace.
    snap["extensions"] = {"albertiq.readiness-preview":True}
    return snap, findings, nvidia.dedicated_capacity_summary(hg, gg, findings)


def strict_int(value):
    if type(value) is not int or value < 0:
        raise GuardStop("critical-counter-invalid")
    return value


def guard_values(host_ram, guest_ram, host_disk, guest_disk, evidence_disk, host_vram):
    values = [strict_int(v) for v in (host_ram,guest_ram,host_disk,guest_disk,evidence_disk,host_vram)]
    minima = [MIN_RAM_HOST,MIN_RAM_GUEST,MIN_DISK,MIN_DISK,MIN_DISK,MIN_VRAM]
    names = ["windows-ram","guest-ram","host-disk","guest-disk","evidence-disk","dedicated-vram"]
    violations = [name for v,m,name in zip(values,minima,names) if v < m]
    if violations:
        raise GuardStop("reserve-breach:"+",".join(violations))
    return dict(zip(names,values))


def observation_value(probe, field):
    if probe.status != "known" or not isinstance(probe.data,dict):
        raise GuardStop("required-provider-unavailable:"+field+":"+probe.status+":"+probe.reason)
    field_value = probe.data.get(field)
    if isinstance(field_value,Field):
        return field_value.value if field_value.status=="known" else None
    return field_value


def gpu_free(probe):
    if probe.status!="known" or not isinstance(probe.data,list) or not probe.data:
        raise GuardStop("host-gpu-telemetry-unavailable:"+probe.status+":"+probe.reason)
    values = [nvidia.numeric(row["memory.free"],MIB) for row in probe.data]
    if any(x.status!="known" for x in values):
        raise GuardStop("host-gpu-telemetry-unavailable")
    return min(x.value for x in values)


def status_summary(snap):
    by_status = {}
    for o in snap["observations"]:
        by_status[o["status"]] = by_status.get(o["status"],0)+1
    missing = []
    required = {
        "host-001": ["cpu.architecture","cpu.physical_cores","cpu.logical_processors","memory.installed_bytes","memory.available_bytes","software.os_family","software.os_version"],
        "guest-001": ["cpu.architecture","cpu.visible_processors","cpu.isa_features","memory.visible_total_bytes","memory.available_bytes","software.os_family","software.kernel_version"],
        "host-storage-001": ["storage.visible_total_bytes","storage.available_bytes"],
        "guest-storage-001": ["storage.visible_total_bytes","storage.available_bytes"],
    }
    known = {(o["subject_id"],o["metric"]) for o in snap["observations"] if o["status"]=="known"}
    for subject,metrics in required.items():
        missing.extend(f"{subject}:{m}" for m in metrics if (subject,m) not in known)
    for entity in snap["entities"]:
        if entity["kind"]=="device":
            for metric in ("accelerator.model","accelerator.dedicated_memory_total_bytes","accelerator.dedicated_memory_free_bytes","device.access"):
                if (entity["id"],metric) not in known:
                    missing.append(entity["id"]+":"+metric)
    return by_status,missing


def safe_write(folder,name,obj):
    data=(json.dumps(obj,indent=2,allow_nan=False)+"\n").encode()
    if len(data)>MIB:
        raise GuardStop("evidence-file-cap")
    total=sum(p.stat().st_size for p in folder.iterdir() if p.is_file())
    if total+len(data)>30*MIB:
        raise GuardStop("evidence-budget")
    path=folder/name
    with path.open("xb") as handle:
        handle.write(data)


def seal(folder):
    entries=[]
    for path in sorted(folder.iterdir()):
        if path.name!="SHA256SUMS" and path.is_file():
            if path.is_symlink():
                raise GuardStop("unexpected-symlink")
            entries.append(f"{digest(path)}  {path.name}")
    if not entries:
        raise GuardStop("empty-evidence")
    with (folder/"SHA256SUMS").open("x") as handle:
        handle.write("\n".join(entries)+"\n")


def verify(folder):
    manifest=folder/"SHA256SUMS"
    if manifest.is_symlink() or manifest.stat().st_size>MIB:
        raise ValueError("invalid ledger")
    listed=set()
    for line in manifest.read_text().splitlines():
        expected,sep,name=line.partition("  ")
        if (not sep or not re.fullmatch(r"[a-f0-9]{64}",expected) or
            not re.fullmatch(r"[A-Za-z0-9._-]+",name) or name in listed or name=="SHA256SUMS"):
            raise ValueError("invalid ledger entry")
        path=folder/name
        if not path.is_file() or path.is_symlink() or digest(path)!=expected:
            raise ValueError("evidence integrity mismatch")
        listed.add(name)
    actual={p.name for p in folder.iterdir() if p.name!="SHA256SUMS"}
    if not listed or listed!=actual:
        raise ValueError("evidence coverage mismatch")


def preflight(root):
    """One bounded readiness preview, not any formal EXP-002 trial."""
    if platform.system()!="Linux" or "microsoft" not in platform.release().lower():
        raise GuardStop("target-is-not-wsl")
    distro=os.environ.get("WSL_DISTRO_NAME")
    if not distro or len(distro)>128 or any(c in distro for c in "\r\n\x00"):
        raise GuardStop("wsl-distribution-identity-unavailable")
    if not shutil.which("powershell.exe") or not shutil.which("wslpath"):
        raise GuardStop("wsl-interop-unavailable")
    start=utcnow()
    tick=time.monotonic()
    peak=0
    def guard():
        nonlocal peak
        if time.monotonic()-tick>60:
            raise GuardStop("readiness-deadline")
        rss=process_tree_rss(os.getpid())
        peak=max(peak,rss)
        if rss>MAX_RSS:
            raise GuardStop("guest-collector-rss-budget")
        mem=native.linux_memory()
        if strict_int(observation_value(mem,"MemAvailable"))<MIN_RAM_GUEST:
            raise GuardStop("guest-ram-reserve")
        if min(shutil.disk_usage(Path.home()).free,shutil.disk_usage(root).free)<MIN_DISK:
            raise GuardStop("disk-reserve")
    def command(argv,timeout=15):
        remaining=60-(time.monotonic()-tick)
        if remaining<=0:
            raise GuardStop("readiness-deadline")
        return bounded_command(argv,min(timeout,remaining),guard)
    native.command=command
    guard()
    try:
        script=command(["wslpath","-w",str(HERE/"host_context.ps1")]).strip()
        win_script=command(["wslpath","-w",str(HERE.parent/"adapters"/"windows_inventory.ps1")]).strip()
        ctx=json.loads(command(["powershell.exe","-NoLogo","-NoProfile","-NonInteractive","-File",script,"-Distro",distro]))
    except (ValueError,OSError,subprocess.CalledProcessError,subprocess.TimeoutExpired):
        raise GuardStop("host-context-query-failed-or-blocked") from None
    if ctx.get("target_match") is not True or ctx.get("registered_matches")!=1 or ctx.get("wsl_version")!=2:
        raise GuardStop("host-distribution-association-unverified")
    drive=ctx.get("backing_drive")
    if not isinstance(drive,str) or not re.fullmatch(r"[A-Z]:",drive):
        raise GuardStop("wsl-backing-volume-unresolved")
    host_executable="nvidia-smi.exe"
    if not shutil.which(host_executable):
        private_path=ctx.get("nvidia_executable")
        if not isinstance(private_path,str) or not private_path:
            raise GuardStop("host-nvidia-provider-not-found")
        host_executable=command(["wslpath","-u",private_path]).strip()
        if not shutil.which(host_executable):
            raise GuardStop("host-nvidia-provider-not-found")
    # Check reserves before remaining inventory. The real monitor is a separate
    # formal-execution prerequisite; readiness has no model or compute workload.
    available=native.windows_query("available",win_script,drive)
    storage=native.windows_query("storage",win_script,drive)
    host_gpu=native.nvidia_query(host_executable)
    guest_mem=native.linux_memory()
    checks=guard_values(observation_value(available,"AvailableBytes"),observation_value(guest_mem,"MemAvailable"),
        observation_value(storage,"FreeSpace"),shutil.disk_usage(Path.home()).free,shutil.disk_usage(root).free,gpu_free(host_gpu))
    # Fixed, minimal read-only providers. Version placeholders are explicitly
    # retained as unresolved when the actual provider version has not been pinned.
    win_probes={"available":available,"storage":storage}
    for key in ("cpu","memory","os"):
        win_probes[key]=native.windows_query(key,win_script,drive)
    guest_probes={"memory":guest_mem,"cpu":native.linux_cpu(),"features":native.linux_features(),"os":native.linux_os(),
                  "affinity":native.linux_affinity(),"cgroup":native.linux_cgroup(),"storage":native.linux_storage(Path.home())}
    guard()
    guest_gpu=native.nvidia_query()
    win=windows.normalize(win_probes)
    guest=linux.normalize(guest_probes)
    hg=nvidia.normalize(host_gpu,"host-001","host",True)
    gg=nvidia.normalize(guest_gpu,"guest-001","guest",True)
    # Record power profile explicitly as readiness metadata, not a vendor profile guarantee.
    end=utcnow()
    snap,findings,capacity=assemble(win,guest,hg,gg,True,"readiness-preview",start,end)
    validation_errors=validate(snap)
    statuses,missing=status_summary(snap)
    # Post-read reserve check uses fresh host queries; normalization timestamps stay original.
    post_available=native.windows_query("available",win_script,drive)
    post_storage=native.windows_query("storage",win_script,drive)
    post_gpu=native.nvidia_query(host_executable)
    post_mem=native.linux_memory()
    post=guard_values(observation_value(post_available,"AvailableBytes"),observation_value(post_mem,"MemAvailable"),
        observation_value(post_storage,"FreeSpace"),shutil.disk_usage(Path.home()).free,shutil.disk_usage(root).free,gpu_free(post_gpu))
    guard()
    report={
        "kind":"readiness-preview-not-formal-execution",
        "status":"READY-FOR-FORMAL-RUNNER-REVIEW" if not (validation_errors or missing or capacity.status!="known") else "REVIEW",
        "formal_gates":"NOT RUN", "provider_statuses":{p["id"]:p["status"] for p in snap["providers"]},
        "observation_status_counts":statuses,"missing_required":missing,"schema_issue_count":len(validation_errors),
        "reconciliation":findings,"dedicated_capacity_status":capacity.status,
        "dedicated_capacity_bytes":capacity.value,
        "host_context":{"target_match":True,"wsl2_registered":True,"backing_drive":drive,"power_profile":ctx.get("power_profile","unknown"),
                        "powershell_version":ctx.get("powershell_version","unknown")},
        "pre_reserves_bytes":checks,"post_reserves_bytes":post,"guest_collector_sampled_peak_rss_bytes":peak,
        "elapsed_ms":round((time.monotonic()-tick)*1000),
        "python":platform.python_version(),"jsonschema":version("jsonschema"),
        "limitations":["readiness-only; no formal three-snapshot protocol","Windows process-tree RSS and <=1 s host monitor not validated",
                        "provider exact versions and privacy export review pending","cgroup limits unknown when ancestor visibility not established",
                        "Windows power scheme is not authoritative vendor performance mode"],
    }
    return report,snap


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preflight",action="store_true")
    mode.add_argument("--verify",type=Path)
    args=parser.parse_args()
    if args.verify:
        try:
            verify(args.verify)
            print("PASS: readiness evidence integrity")
            return 0
        except (OSError,ValueError,GuardStop):
            print("FAIL: readiness evidence integrity")
            return 1
    root=Path.home()/"AlbertIQ"/"evidence"/"EXP-002"/"readiness"
    if shutil.disk_usage(Path.home()).free<MIN_DISK:
        print("STOPPED: insufficient evidence disk reserve")
        return 2
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    run=root/("preflight-"+utcnow().strftime("%Y%m%dT%H%M%S%fZ"))
    run.mkdir(mode=0o700)
    os.umask(0o077)
    result=1
    try:
        report,snap=preflight(run)
        safe_write(run,"snapshot.private.json",snap)
        safe_write(run,"report.json",report)
        result=0 if report["status"]=="READY-FOR-FORMAL-RUNNER-REVIEW" else 1
    except (GuardStop,FileNotFoundError,PermissionError,subprocess.TimeoutExpired,subprocess.CalledProcessError,ValueError,OSError,KeyError,TypeError) as exc:
        reason=str(exc) if isinstance(exc,GuardStop) else type(exc).__name__
        report={"kind":"readiness-preview-not-formal-execution","status":"STOPPED","reason":reason,"formal_gates":"NOT RUN"}
        safe_write(run,"report.json",report)
    finally:
        safe_write(run,"manifest.json",{"phase":"C1-readiness","contract":"0.1.0-draft",
            "source_hashes":{p.name:digest(p) for p in [HERE/"run_exp002.py",HERE/"host_context.ps1",HERE/"bounded.py",HERE.parent/"contract"/"node-capability.schema.json",
            HERE.parent/"contract"/"validate_snapshot.py",HERE.parent/"adapters"/"discovery.py",HERE.parent/"adapters"/"linux_adapter.py",HERE.parent/"adapters"/"windows_adapter.py",HERE.parent/"adapters"/"nvidia_adapter.py",HERE.parent/"adapters"/"native_sources.py",HERE.parent/"adapters"/"windows_inventory.ps1"]}})
        seal(run)
        verify(run)
    print(json.dumps(report,indent=2))
    print("Evidence integrity: PASS")
    print("Evidence run ID:",run.name)
    return result


if __name__=="__main__":
    sys.exit(main())
