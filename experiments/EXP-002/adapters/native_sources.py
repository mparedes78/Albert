"""Read-only provider entry points for later orchestration.

Do not call on MAXIOMEN until the Phase C readiness and execution gates.
Importing this module does not access provider data.
"""
import json
import os
import platform
import re
import shutil
import subprocess
from pathlib import Path
from discovery import Probe, Field, absent, utcnow
from linux_adapter import parse_meminfo, parse_cpuinfo, parse_lscpu, cgroup_location, parse_cgroup_hierarchy
from nvidia_adapter import FIELDS, parse_csv

MAX_OUTPUT = 1048576


def probe_action(action, version="unknown"):
    start = utcnow()
    try:
        return Probe(action(), start, utcnow(), version=version)
    except FileNotFoundError:
        return Probe(None, start, utcnow(), "unavailable", "provider-not-found", version)
    except PermissionError:
        return Probe(None, start, utcnow(), "error", "permission-denied", version)
    except subprocess.TimeoutExpired:
        return Probe(None, start, utcnow(), "error", "timeout", version)
    except subprocess.CalledProcessError:
        return Probe(None, start, utcnow(), "error", "nonzero-exit", version)
    except (UnicodeError, ValueError, TypeError, KeyError, OSError):
        return Probe(None, start, utcnow(), "error", "invalid-provider-result", version)


def read_text(path):
    with Path(path).open("rb") as f:
        data = f.read(MAX_OUTPUT + 1)
    if len(data) > MAX_OUTPUT:
        raise ValueError("read limit")
    return data.decode("utf-8")


def command(argv, timeout=15):
    """Scope-limited caller supplies fixed read-only argv; no shell or privilege changes."""
    if not 0 < timeout <= 15:
        raise ValueError("provider timeout out of bounds")
    process = subprocess.run(argv, capture_output=True, check=True, timeout=timeout,
                             env={**os.environ, "LC_ALL": "C"})
    if len(process.stdout) > MAX_OUTPUT or len(process.stderr) > MAX_OUTPUT:
        raise ValueError("output limit")
    # Raw stderr and argv are not returned. A production bounded-stream runner is pending.
    return process.stdout.decode("utf-8-sig")


def linux_cpu(executable="lscpu"):
    return probe_action(lambda: parse_lscpu(command([executable, "-J"])), "util-linux-lscpu")


def linux_features():
    return probe_action(lambda: {"features": parse_cpuinfo(read_text("/proc/cpuinfo"))}, "linux-procfs")


def linux_memory():
    return probe_action(lambda: parse_meminfo(read_text("/proc/meminfo")), "linux-procfs")


def linux_affinity():
    return probe_action(lambda: {"count": len(os.sched_getaffinity(0))}, "linux-sched-affinity")


def linux_os():
    def collect():
        info = platform.freedesktop_os_release()
        return {"family": platform.system(), "version": info.get("VERSION_ID"), "kernel": platform.release()}
    return probe_action(collect, "linux-os-release")


def linux_storage(path):
    def collect():
        stat = os.statvfs(path)
        return {"total": stat.f_blocks * stat.f_frsize, "available": stat.f_bavail * stat.f_frsize}
    return probe_action(collect, "posix-statvfs")


def linux_cgroup(full_root_confirmed=False):
    def collect():
        location = cgroup_location(read_text("/proc/self/cgroup"), read_text("/proc/self/mountinfo"))
        if location is None:
            return {k: absent("unknown", "unified-cgroup-unresolved") for k in ("cpu", "memory", "swap", "charge")}
        mount, leaf, root = location
        levels = []
        node = leaf
        # Collect only fixed read-only files within the resolved mount hierarchy.
        while True:
            level = {}
            for name in ("cpu.max", "memory.max", "memory.swap.max", "memory.current"):
                try:
                    level[name] = read_text(node / name)
                except FileNotFoundError:
                    level[name] = None
            # The global root has no per-cgroup hard ceilings. Never assume a
            # namespace-visible root is global; the orchestrator must establish it.
            if node == mount and full_root_confirmed and str(root) == "/":
                for name, default in (("cpu.max", "max 100000"), ("memory.max", "max"), ("memory.swap.max", "max")):
                    if level[name] is None:
                        level[name] = default
            levels.append(level)
            if node == mount:
                break
            node = node.parent
        return parse_cgroup_hierarchy(levels, complete=full_root_confirmed and str(root) == "/")
    return probe_action(collect, "linux-cgroup-v2")


def nvidia_query(executable="nvidia-smi"):
    # UUID is only a private transient reconciliation key. Not in exported fragments.
    def collect():
        resolved = shutil.which(executable)
        if not resolved and executable == "nvidia-smi":
            fallback = Path("/usr/lib/wsl/lib/nvidia-smi")
            if fallback.is_file():
                resolved = str(fallback)
        if not resolved:
            raise FileNotFoundError
        return parse_csv(command([resolved, "--query-gpu=" + ",".join(FIELDS), "--format=csv,noheader,nounits"]))
    return probe_action(collect, "nvidia-smi-version-unverified")


def windows_query(query, script, drive="C:", executable="powershell.exe"):
    if query not in {"cpu", "memory", "available", "os", "storage"}:
        raise ValueError("query not allowlisted")
    if not re.fullmatch(r"[A-Za-z]:", drive):
        raise ValueError("drive must be a local drive letter")
    # In WSL, Phase C supplies the already-resolved Windows path to the script.
    return probe_action(lambda: json.loads(command([
        executable, "-NoLogo", "-NoProfile", "-NonInteractive", "-File", str(script),
        "-Query", query, "-Drive", drive])), "windows-cim-version-unverified")
