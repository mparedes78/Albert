#!/usr/bin/env python3
"""Run bounded, process-isolated OpenMP A/B diagnostics on MAXIOMEN."""
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import statistics
import subprocess
import sys
import time

GIB = 1024 ** 3
MIB = 1024 ** 2
BUILD = 13368
COMMIT = "7b923e60a"
ARCHIVE_SHA = "20bc773e5520fd593df1cd7f51d9845f4b7e565296fbda940db739727358ba83"
THREADS = (4, 8, 16)
SPINS = (300000, 0)
TIMEOUT = 60
FIELDS = ("case", "round", "threads", "spin", "poll", "status", "exit_code",
          "rate", "elapsed_s", "start_utc", "end_utc", "note")

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hash_compat(f)

def hash_compat(f):
    h = hashlib.sha256()
    for chunk in iter(lambda: f.read(1024 * 1024), b""):
        h.update(chunk)
    return h.hexdigest()

def write_json(p, obj):
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

def read_text(p):
    try:
        return Path(p).read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None

def disk_bytes(p):
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file() and not f.is_symlink())

def mem_state(pid=None):
    raw = read_text("/proc/meminfo")
    if not raw:
        raise RuntimeError("Guest memory telemetry unavailable")
    vals = {}
    for line in raw.splitlines():
        key, _, v = line.partition(":")
        if key in ("MemAvailable", "SwapTotal", "SwapFree"):
            vals[key] = int(v.split()[0]) * 1024
    if len(vals) != 3:
        raise RuntimeError("Guest memory telemetry incomplete")
    result = {"utc": utc(), "available_bytes": vals["MemAvailable"],
              "swap_used_bytes": vals["SwapTotal"] - vals["SwapFree"]}
    if pid:
        status = read_text(f"/proc/{pid}/status")
        match = re.search(r"^VmRSS:\s+(\d+)\s+kB", status or "", re.M)
        result["rss_bytes"] = int(match.group(1)) * 1024 if match else None
    return result

def cgroup_state():
    membership = read_text("/proc/self/cgroup")
    root = Path("/sys/fs/cgroup")
    candidates = {root, root / "cpu", root / "cpu,cpuacct", root / "cpuset"}
    for line in (membership or "").splitlines():
        parts = line.split(":", 2)
        if len(parts) == 3:
            for controller in parts[1].split(",") + [""]:
                base = root / controller
                suffix = parts[2].lstrip("/")
                candidates.add(base / suffix)
    values = {}
    for p in sorted(candidates):
        for name in ("cpu.max", "cpu.stat", "cpu.cfs_quota_us", "cpu.cfs_period_us",
                     "cpuset.cpus", "cpuset.cpus.effective", "cpu.pressure"):
            value = read_text(p / name)
            if value is not None:
                values[str(p / name)] = value
    return {"membership": membership, "values": values,
            "cpu_pressure": read_text("/proc/pressure/cpu")}

def cmd_text(argv, env=None, cwd=None):
    try:
        p = subprocess.run(argv, env=env, cwd=cwd, capture_output=True, text=True,
                           errors="replace", timeout=20)
        return f"exit={p.returncode}\n{p.stdout}\n{p.stderr}"
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"unavailable: {type(e).__name__}"

def matrix():
    result = []
    for i in range(3):
        order = THREADS[i:] + THREADS[:i]
        for t in order:
            spins = SPINS if (i + THREADS.index(t)) % 2 == 0 else SPINS[::-1]
            for s in spins:
                result.append({"case": f"R{i+1}-T{t:02d}-S{s}", "round": i+1,
                               "threads": t, "spin": s, "poll": 0})
    return result

def parse_result(stdout, stderr, case):
    expected = {"build_number": BUILD, "n_threads": case["threads"], "poll": 0,
                "n_prompt": 0, "n_gen": 8, "n_gpu_layers": 0}
    records = []
    for line in stdout.splitlines():
        if line.lstrip().startswith("{"):
            records.append(json.loads(line))
    if len(records) != 1 or not isinstance(records[0], dict):
        raise ValueError("expected exactly one JSONL benchmark object")
    r = records[0]
    for k, v in expected.items():
        if int(r[k]) != v:
            raise ValueError(f"unexpected {k}")
    if not str(r["build_commit"]).startswith(COMMIT):
        raise ValueError("unexpected build commit")
    if str(r.get("backends", r.get("backend", ""))).upper() != "CPU":
        raise ValueError("non-CPU benchmark backend")
    for k in ("no_kv_offload", "no_op_offload"):
        if k in r and str(r[k]).lower() not in ("1", "true"):
            raise ValueError(f"unexpected {k}")
    # libgomp displays the effective setting in its own diagnostic output.
    # Check both streams in case the build redirects diagnostics to stdout.
    spin_values = re.findall(r"GOMP_SPINCOUNT\s*=\s*['\"]?(\d+)", stderr + "\n" + stdout)
    if not spin_values or any(int(v) != case["spin"] for v in spin_values):
        raise ValueError("missing or inconsistent effective GOMP_SPINCOUNT")
    rate = float(r["avg_ts"])
    if not math.isfinite(rate) or rate <= 0:
        raise ValueError("invalid avg_ts")
    return rate

def stop_process(p):
    if p.poll() is None:
        try:
            os.killpg(p.pid, signal.SIGTERM)
            p.wait(timeout=2)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()
        except ProcessLookupError:
            p.wait()

def trial(root, runtime, model, case, out):
    folder = out / "runs" / case["case"]
    folder.mkdir(parents=True)
    before = mem_state()
    before_cgroup = cgroup_state()
    env = os.environ.copy()
    env.update(GOMP_SPINCOUNT=str(case["spin"]), OMP_DISPLAY_ENV="VERBOSE",
               LD_LIBRARY_PATH=str(runtime))
    argv = [str(runtime / "llama-bench"), "-m", str(model), "-dev", "none",
            "-ngl", "0", "-nkvo", "1", "-nopo", "1", "-t", str(case["threads"]),
            "--poll", "0", "-p", "0", "-n", "8", "-r", "1", "--no-warmup",
            "-o", "jsonl", "--progress"]
    rec = dict(case, start_utc=utc(), rate=None, status="FAILED", exit_code=None,
               elapsed_s=None, note="")
    p = None
    start = time.monotonic()
    with (folder/"stdout.jsonl").open("w") as stdout, (folder/"stderr.log").open("w") as stderr, (folder/"telemetry.jsonl").open("w") as telemetry:
        try:
            if before["available_bytes"] < 2 * GIB or shutil.disk_usage(root).free < 10 * GIB:
                rec.update(status="RESOURCE_STOP", note="guest reserve preflight failed")
            else:
                p = subprocess.Popen(argv, cwd=runtime, env=env, stdout=stdout, stderr=stderr,
                                     start_new_session=True)
                next_sample = start
                while p.poll() is None:
                    now = time.monotonic()
                    if now - start >= TIMEOUT:
                        rec.update(status="TIMEOUT", exit_code=124, note="60-second bound")
                        stop_process(p)
                        break
                    if now >= next_sample:
                        m = mem_state(p.pid)
                        telemetry.write(json.dumps(m) + "\n"); telemetry.flush()
                        if m["available_bytes"] < 2 * GIB or m["swap_used_bytes"] > before["swap_used_bytes"] or shutil.disk_usage(root).free < 10 * GIB:
                            rec.update(status="RESOURCE_STOP", note="guest memory/swap/disk reserve changed")
                            stop_process(p); break
                        if disk_bytes(out) > 240 * MIB:
                            rec.update(status="RESOURCE_STOP", note="evidence budget guard")
                            stop_process(p); break
                        next_sample = now + 1
                    time.sleep(0.1)
                if rec["status"] not in ("TIMEOUT", "RESOURCE_STOP"):
                    rec["exit_code"] = p.returncode
                    rec["status"] = "COMPLETED" if p.returncode == 0 else "FAILED"
        except KeyboardInterrupt:
            rec.update(status="INTERRUPTED", note="operator cancelled")
        except (OSError, RuntimeError) as e:
            rec.update(status="RESOURCE_STOP", note=f"automation stop: {type(e).__name__}")
        finally:
            if p is not None:
                stop_process(p)
                if rec["exit_code"] is None:
                    rec["exit_code"] = p.returncode
            rec["elapsed_s"] = round(time.monotonic() - start, 3)
            rec["end_utc"] = utc()
    if rec["status"] == "COMPLETED":
        try:
            rec["rate"] = parse_result(read_text(folder/"stdout.jsonl") or "",
                                       read_text(folder/"stderr.log") or "", case)
            rec["status"] = "VALID"
        except (ValueError, KeyError, TypeError, OverflowError) as e:
            rec.update(status="INVALID", note=str(e))
    try:
        final_mem = mem_state()
        if final_mem["available_bytes"] < 2 * GIB or final_mem["swap_used_bytes"] > before["swap_used_bytes"] or shutil.disk_usage(root).free < 10 * GIB:
            if rec["status"] not in ("INTERRUPTED", "RESOURCE_STOP"):
                rec.update(status="RESOURCE_STOP", rate=None, note="final guest reserve changed")
    except (OSError, RuntimeError):
        final_mem = None
        rec.update(status="RESOURCE_STOP", rate=None, note="final guest telemetry unavailable")
    write_json(folder/"metadata.json", {"result": rec, "argv": argv,
               "controlled_environment": {k: env[k] for k in ("GOMP_SPINCOUNT", "OMP_DISPLAY_ENV", "LD_LIBRARY_PATH")},
               "memory_before": before, "memory_after": final_mem,
               "cgroup_before": before_cgroup, "cgroup_after": cgroup_state()})
    print(f"{case['case']}: {rec['status']} {rec['rate'] if rec['rate'] is not None else ''}", flush=True)
    return rec

def aggregate(rows):
    data = {}
    for t in THREADS:
        for s in SPINS:
            group = [r for r in rows if r["threads"] == t and r["spin"] == s]
            vals = [r["rate"] for r in group if r["status"] == "VALID"]
            data[(t,s)] = {"valid": len(vals),
                "timeouts": sum(r["status"] == "TIMEOUT" for r in group),
                "other": len(group) - len(vals) - sum(r["status"] == "TIMEOUT" for r in group),
                "mean": statistics.mean(vals) if vals else None,
                "median": statistics.median(vals) if vals else None,
                "sd": statistics.stdev(vals) if len(vals)>1 else None}
    valid_matrix = len(rows) == 18 and all(r["status"] in ("VALID","TIMEOUT") for r in rows)
    passing = []
    if valid_matrix:
        for t in (8,16):
            a,b = data[(t,300000)],data[(t,0)]
            if b["valid"] == 3 and ((a["valid"] == 3 and b["median"]/a["median"] >= 2) or (a["timeouts"] >= 2 and a["other"] == 0)):
                passing.append(t)
    return data, passing

def fmt(v):
    return "N/A" if v is None else f"{v:.4f}"

def results(out, rows, manifest):
    with (out/"results.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader();writer.writerows(rows)
    data, passing = aggregate(rows)
    public = [
        "# PROB-001 — controlled A/B diagnostic results",
        "", "**Supplemental similar case, not a new bug or novel workaround claim.**",
        "", f"UTC run ID: {manifest['run_id']}",
        f"- Build: {BUILD}, {COMMIT}; CPU-only official package",
        f"- Model SHA-256: {manifest['model_sha256']}",
        f"- CPU archive SHA-256: {manifest['archive_sha256']}",
        f"- Bench SHA-256: {manifest['bench_sha256']}",
        f"- CPU backend SHA-256: {manifest['cpu_plugin_sha256']}",
        f"- GNU libgomp SHA-256: {manifest['libgomp_sha256']}",
        f"- Guest kernel release: {manifest['kernel_release']}",
        f"- Visible logical CPUs: {manifest['visible_cpu_count']}; CPUs allowed by affinity: {manifest['affinity_cpu_count']}",
        f"- Guest cgroup CPU controls (observed values, scope not inferred): {manifest['cpu_controls_summary']}",
        f"- GNU libgomp package version: {manifest['libgomp_package_version']}",
        "- AC, Performance and host reserves: operator-confirmed only; thermal/host telemetry not independently captured.",
        "- Same model, CPU-only binary, tg8, no warmup, poll=0, 60s per invocation, three independent invocations per setting.",
        "", "| Case | Threads | Spin | Status | Exit | t/s | Elapsed s |",
        "|---|---:|---:|---|---:|---:|---:|"]
    for r in rows:
        public.append(f"| {r['case']} | {r['threads']} | {r['spin']} | {r['status']} | {r.get('exit_code') if r.get('exit_code') is not None else 'N/A'} | {fmt(r.get('rate'))} | {fmt(r.get('elapsed_s'))} |")
    public += ["", "| Threads | Spin | Valid/3 | Timeouts | Other | Mean t/s | Median t/s | Sample SD |", "|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for (t,s), x in data.items():
        public.append(f"| {t} | {s} | {x['valid']}/3 | {x['timeouts']} | {x['other']} | {fmt(x['mean'])} | {fmt(x['median'])} | {fmt(x['sd'])} |")
    public += [""]
    for t in THREADS:
        a,b = data[t,300000],data[t,0]
        if a["valid"] == b["valid"] == 3:
            public.append(f"- {t} threads: median treatment/control = {b['median']/a['median']:.3f}x.")
        elif b["valid"]==3 and a["timeouts"]:
            public.append(f"- {t} threads: treatment completed 3/3; controls had {a['timeouts']} timeout(s). No numeric ratio.")
    public += ["", "**Diagnostic gate:** " + (f"candidate mitigation criterion met at {passing} threads; manual review remains required." if passing else "INCONCLUSIVE / criterion not demonstrated."),
               "", "No universal performance claim, no new defect or patch claim, no formal EXP-001 acceptance. Review and redact before sharing."]
    (out/"PUBLIC_RESULTS.md").write_text("\n".join(public)+"\n",encoding="utf-8")
    files = sorted(p for p in out.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
    (out/"SHA256SUMS").write_text("".join(f"{sha(p)}  {p.relative_to(out)}\n" for p in files),encoding="utf-8")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-preconditions", action="store_true",
        help="Confirm AC/Performance, safe thermals, closed heavy apps, host memory/storage reserves")
    args = parser.parse_args()
    if not args.confirm_preconditions:
        parser.error("Read TEST_PLAN.md and confirm the operator preconditions first.")
    root = Path(__file__).resolve().parents[4]
    artifacts = root/"experiments/EXP-001/artifacts"
    runtime = artifacts/"runtime/cpu-b13368/llama-b13368"
    archive = artifacts/"runtime/llama-b13368-bin-ubuntu-x64.tar.gz"
    model = artifacts/"Qwen3-4B-Q4_K_M.gguf"
    bench = runtime/"llama-bench"
    plugin = runtime/"libggml-cpu-alderlake.so"
    for p in (bench, plugin, archive, model):
        if not p.is_file():
            raise SystemExit(f"Required pinned artifact missing: {p.name}")
    if mem_state()["available_bytes"] < 2*GIB or shutil.disk_usage(root).free < 10*GIB or disk_bytes(artifacts) > 5*GIB:
        raise SystemExit("Guest memory, disk reserve or artifact budget preflight failed.")
    if sha(archive) != ARCHIVE_SHA:
        raise SystemExit("CPU archive SHA-256 mismatch.")
    env = dict(os.environ, LD_LIBRARY_PATH=str(runtime))
    version = cmd_text([str(bench),"--version"], env, runtime)
    if str(BUILD) not in version or COMMIT not in version:
        raise SystemExit("Pinned llama-bench version/commit not verified.")
    ldd = cmd_text(["ldd",str(plugin)],env,runtime)
    match = re.search(r"libgomp\.so\.1\s*=>\s*(/\S+)",ldd)
    if not match or not Path(match.group(1)).is_file():
        raise SystemExit("GNU libgomp dependency could not be identified.")
    lib = Path(match.group(1))
    pkg = cmd_text(["dpkg-query","-W","-f=${Version}","libgomp1"])
    pkg_m = re.search(r"^exit=0\n([0-9][0-9A-Za-z.+:~_-]*)",pkg)
    run_id = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out = root/"evidence/EXP-001/PROB-001/github-ab"/run_id
    out.mkdir(parents=True)
    print(f"Preparing pinned artifacts and manifest. Evidence: {out}", flush=True)
    cg = cgroup_state()
    controls = sorted({f"{Path(k).name}={v}" for k,v in cg["values"].items()
                       if Path(k).name in ("cpu.max", "cpu.cfs_quota_us", "cpu.cfs_period_us", "cpuset.cpus.effective") and v})
    manifest = {"run_id":run_id,"script_sha256":sha(Path(__file__)),
        "visible_cpu_count":os.cpu_count(), "affinity_cpu_count":len(os.sched_getaffinity(0)),
        "cpu_controls_summary":"; ".join(controls) if controls else "not detected; effective quota unknown",
        "model_sha256":sha(model),"archive_sha256":ARCHIVE_SHA,"bench_sha256":sha(bench),
        "cpu_plugin_sha256":sha(plugin),"libgomp_sha256":sha(lib),
        "libgomp_package_version":pkg_m.group(1) if pkg_m else "unknown",
        "kernel_release":os.uname().release,"operator_confirmed_preconditions":True,
        "timeout_s":TIMEOUT,"matrix":matrix(),"scope":"diagnostic only"}
    write_json(out/"manifest.json",manifest)
    inv = {"version":version,"ldd":ldd,"os_release":read_text("/etc/os-release"),
           "cpu":cmd_text(["lscpu"]),"affinity":sorted(os.sched_getaffinity(0)),
           "cgroup":cgroup_state(),"initial_memory":mem_state(),
           "openmp_help":cmd_text([str(bench),"--help"],dict(env,OMP_DISPLAY_ENV="VERBOSE"),runtime)}
    (out/"inventory.txt").write_text(json.dumps(inv,indent=2)+"\n",encoding="utf-8")
    rows=[]
    try:
        for c in matrix():
            rec = trial(root,runtime,model,c,out)
            rows.append(rec)
            if rec["status"] in ("RESOURCE_STOP","INTERRUPTED"):
                break
            time.sleep(2)
    except KeyboardInterrupt:
        print("Operator interrupted between runs.",flush=True)
    finally:
        completed={r["case"] for r in rows}
        for c in matrix():
            if c["case"] not in completed:
                rows.append(dict(c,status="NOT_RUN",rate=None,note="run stopped before case"))
        results(out,rows,manifest)
        print(f"Review: {out/'PUBLIC_RESULTS.md'}",flush=True)
    return 0 if all(r["status"] in ("VALID","TIMEOUT") for r in rows) else 2

if __name__=="__main__":
    sys.exit(main())
