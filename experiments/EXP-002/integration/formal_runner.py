"""EXP-002 three-capture runner with explicit owner authorization.
Unresolved provenance and privacy limitations remain explicit gate dispositions.
"""
import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import statistics
import subprocess
import sys
import time

import run_exp002 as c1
import run_capture_c22b as collector
import formal_review as review
import private_provenance as provenance
import public_projection as privacy
from bounded import bounded_command, GuardStop
from validate_snapshot import load_snapshot

HERE=Path(__file__).resolve().parent
EXP=HERE.parent
MAX_BYTES=30*2**20
MAX_FILE=2**20
ROUNDS=3
INTERVAL=10
PASS="INTEGRATED-CAPTURE-PROBE-PASS"
# Existing target probe supports only the approved primary backing volume.


def now():
    return datetime.now(timezone.utc)


def gate(status,reason):
    return {"status":status,"reason":reason}


def gate_results(snapshots,bundles,fixtures_pass,candidate_count,evaluation_time):
    gates={g:gate("NOT RUN","formal-capture-incomplete") for g in review.GATES}
    gates["EXP002-T05"]=gate("PASS" if fixtures_pass else "FAIL",
                            "fixed-offline-fixture-suites-passed" if fixtures_pass else "fixture-suite-failed")
    if len(snapshots)!=3 or len(bundles)!=3:
        return gates,None
    comparison=review.review_triplet(snapshots,evaluation_time)
    issues=comparison["issues"]
    gpu=provenance.compare_private_gpu_identity(bundles)
    stable=comparison["static_alias_comparison"]=="CONSISTENT"
    gates["EXP002-T01"]=gate("INCONCLUSIVE" if stable and gpu=="CONSISTENT" else "FAIL",
                             "stable-aliases-and-gpu-but-independent-host-identity-unverified" if stable and gpu=="CONSISTENT" else "topology-or-identity-discrepancy")
    gates["EXP002-T02"]=gate("INCONCLUSIVE" if not issues else "FAIL",
                             "required-inventory-consistent-but-backend-support-evidence-incomplete" if not issues else "triplet-validation-discrepancy")
    # Structural/range checks and freshness are evaluated from private snapshots.
    if not issues and len(comparison["freshness"])==3:
        gates["EXP002-T03"]=gate("PASS","valid-dynamic-observations-and-consumer-freshness-reported")
    else:
        gates["EXP002-T03"]=gate("FAIL","triplet-temporal-or-validation-discrepancy")
    gates["EXP002-T04"]=gate("INCONCLUSIVE" if gpu=="CONSISTENT" else "FAIL",
                             "gpu-identity-consistent-but-shared-memory-and-backing-storage-evidence-incomplete" if gpu=="CONSISTENT" else "gpu-identity-discrepancy")
    gates["EXP002-T06"]=gate("INCONCLUSIVE" if not issues else "FAIL",
                             "source-replay-passed-but-complete-raw-provenance-and-cancellation-unverified" if not issues else "triplet-validation-discrepancy")
    gates["EXP002-T07"]=gate("INCONCLUSIVE" if candidate_count==3 else "FAIL",
                             "local-allowlist-candidates-pass-owner-review-pending" if candidate_count==3 else "candidate-review-incomplete")
    return gates,{"triplet":comparison,"private_gpu_identity":gpu}


def files(root):
    result={}
    for path in sorted(root.rglob("*")):
        rel=path.relative_to(root).as_posix()
        if path.is_symlink():
            raise ValueError("evidence-symlink")
        if path.is_dir():
            if not re.fullmatch(r"round-0[1-3]",rel):
                raise ValueError("evidence-directory-unexpected")
            continue
        if rel=="TREE-SHA256.json": continue
        if not re.fullmatch(r"(?:round-0[1-3]/)?[A-Za-z0-9._-]+",rel):
            raise ValueError("evidence-name-invalid")
        s=path.stat()
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077 or s.st_size>MAX_FILE:
            raise ValueError("evidence-file-invalid")
        result[rel]=s.st_size
        if len(result)>64 or sum(result.values())>MAX_BYTES-MAX_FILE:
            raise ValueError("experiment-evidence-budget")
    return result


def seal_tree(root):
    listing=files(root)
    manifest={name:{"size":size,"sha256":c1.digest(root/name)} for name,size in listing.items()}
    c1.safe_write(root,"TREE-SHA256.json",manifest)
    verify_tree(root)


def verify_tree(root):
    path=root/"TREE-SHA256.json"
    if path.is_symlink() or path.stat().st_size>MAX_FILE:
        raise ValueError("tree-ledger-invalid")
    ledger=load_snapshot(path)
    listing=files(root)
    if set(ledger)!=set(listing) or sum(listing.values())+path.stat().st_size>MAX_BYTES:
        raise ValueError("tree-coverage-or-budget")
    for name,size in listing.items():
        if ledger[name]!={"size":size,"sha256":c1.digest(root/name)}:
            raise ValueError("tree-integrity-mismatch")


def fixture_suite():
    # Fixed offline suites; bounded subprocess stdout includes unittest count.
    # No provider invocation. Per-suite 15 s, combined <=60 s.
    start=time.monotonic()
    rows=[]
    script=("import sys, unittest, pathlib; sys.path.insert(0,str(pathlib.Path(sys.argv[1]).parent)); "
            "suite=unittest.defaultTestLoader.discover(sys.argv[1]); "
            "count=suite.countTestCases(); "
            "r=unittest.TextTestRunner(stream=sys.stdout,verbosity=0).run(suite); "
            "print('CASE_COUNT='+str(count)); sys.exit(0 if r.wasSuccessful() else 1)")
    expected={"contract":37,"adapters":48,"integration":163}
    for name in ("contract","adapters","integration"):
        remaining=60-(time.monotonic()-start)
        if remaining<=0: return rows,False
        tick=time.monotonic()
        try:
            text=bounded_command([sys.executable,"-B","-c",script,str(EXP/name)],min(15,remaining))
            counts=re.findall(r"(?m)^CASE_COUNT=([0-9]+)$",text)
            passed=len(counts)==1 and int(counts[0])==expected[name]
            rows.append({"suite":name,"count":int(counts[0]) if counts else 0,
                         "status":"PASS" if passed else "FAIL","elapsed_ms":round((time.monotonic()-tick)*1000,3)})
            if not passed: return rows,False
        except (OSError,ValueError,RuntimeError,subprocess.SubprocessError):
            rows.append({"suite":name,"status":"FAIL","reason":"fixture-command-failed"})
            return rows,False
    return rows,time.monotonic()-start<=60


def reserve():
    if shutil.disk_usage(Path.home()).free<c1.MIN_DISK+MAX_BYTES:
        raise GuardStop("evidence-disk-reserve")
    if c1.strict_int(c1.observation_value(c1.native.linux_memory(),"MemAvailable"))<c1.MIN_RAM_GUEST:
        raise GuardStop("guest-ram-reserve")


def run_round(folder):
    report,snap=collector.capture(folder,"C:",True,True)
    if snap is not None:
        c1.safe_write(folder,"snapshot.private.json",snap)
    c1.safe_write(folder,"report.json",report)
    c1.seal(folder);c1.verify(folder)
    if report["status"]!=PASS:
        return report
    # Keep public review candidate separate from private snapshot and source.
    bundle=load_snapshot(folder/provenance.FILE_NAME)
    provenance.verify_bundle(bundle,snap)
    candidate,summary=privacy.candidate(snap)
    c1.safe_write(folder.parent,f"{folder.name}.public-candidate.json",candidate)
    return report


def host_cleanup_status(report):
    rows=report.get("host_provider_reports")
    expected=collector.HOST_SEQUENCE[:2]+["nvidia-version"]+collector.HOST_SEQUENCE[2:]
    if (report.get("host_status")=="PASS" and isinstance(rows,list)
        and [r.get("provider") for r in rows]==expected
        and all(r.get("status")=="PASS" and r.get("cleanup_status")=="verified-empty"
                and r.get("natural_job_empty") is True and r.get("exit_code")==0 for r in rows)):
        return "verified-empty"
    return "UNVERIFIED"


def run_sequence(root,collect=run_round,clock=time.monotonic,wait=time.sleep,guard=reserve):
    attempts=[];reason=None
    previous=None
    for i in range(1,ROUNDS+1):
        if previous is not None:
            try: wait(INTERVAL)
            except KeyboardInterrupt:
                reason="interrupted-no-retry";break
        tick=clock()
        if previous is not None and tick-previous<INTERVAL:
            reason="interval-too-short";break
        try:
            guard()
            # Reserve conservative maximum evidence for one additional round.
            if sum(files(root).values())+6*MAX_FILE>MAX_BYTES-MAX_FILE:
                raise GuardStop("aggregate-evidence-reserve")
        except (ValueError,OSError,GuardStop):
            reason="pre-round-guard-stopped";break
        folder=root/f"round-{i:02d}";folder.mkdir(mode=0o700)
        try:
            report=collect(folder)
        except KeyboardInterrupt:
            attempts.append({"round":i,"status":"INTERRUPTED","cleanup":"UNVERIFIED"})
            reason="interrupted-no-retry";break
        except (ValueError,OSError,RuntimeError,KeyError,TypeError,subprocess.SubprocessError):
            attempts.append({"round":i,"status":"STOPPED","reason":"round-operation-failed","cleanup":"UNVERIFIED"})
            reason="round-operation-failed";break
        previous=clock()
        elapsed=previous-tick
        attempts.append({"round":i,"status":report.get("status","STOPPED"),
                         "elapsed_seconds":round(elapsed,3),"host_cleanup":host_cleanup_status(report)})
        if not math.isfinite(elapsed) or elapsed<0 or elapsed>60:
            reason="round-deadline";break
        if report.get("status")!=PASS:
            reason="round-not-passed-no-retry";break
    return attempts,reason


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute",action="store_true")
    parser.add_argument("--authorize",choices=["EXP-002"])
    parser.add_argument("--review-only",action="store_true")
    args=parser.parse_args()
    if args.review_only and not args.execute and args.authorize is None:
        print(json.dumps({"status":"READY-FOR-OWNER-REVIEW","rounds":3,"interval_seconds":10,
                          "formal_gates":"NOT RUN","limitations":["incomplete raw/CIM provenance","cancellation on interop interruption unverified","public candidate requires owner approval"]},indent=2))
        return 0
    if not args.execute or args.authorize!="EXP-002" or args.review_only:
        parser.error("explicit owner authorization required")
    if collector.platform.system()!="Linux" or "microsoft" not in collector.platform.release().lower():
        print("STOPPED: WSL target required");return 2
    os.umask(0o077)
    base=Path.home()/"AlbertIQ"/"evidence"/"EXP-002"/"formal"
    reserve();base.mkdir(mode=0o700,parents=True,exist_ok=True);privacy.private_dir(base)
    root=base/("formal-"+now().strftime("%Y%m%dT%H%M%S%fZ"));root.mkdir(mode=0o700)
    source_paths=sorted(p for directory in ("integration","adapters","contract") for p in (EXP/directory).rglob("*")
                        if p.is_file() and p.suffix in (".py",".ps1",".json"))
    source_paths.append(EXP/"EXP-002_Design_Protocol_v0.1.0-draft.md")
    source_hashes={p.relative_to(EXP).as_posix():c1.digest(p) for p in source_paths}
    c1.safe_write(root,"manifest.json",{"experiment":"EXP-002","authorization":"explicit-cli-owner-approval",
                   "started_utc":now().isoformat(),"source_hashes":source_hashes,"rounds":3,"spacing_seconds":10,
                   "limitations":["known provenance gaps","no retries","sampling not continuous proof","no publication"]})
    fixtures,passed=fixture_suite()
    c1.safe_write(root,"fixtures.json",{"suites":fixtures,"passed":passed})
    attempts=[];reason="fixtures-failed"
    if passed:
        try: attempts,reason=run_sequence(root)
        except KeyboardInterrupt: reason="interrupted-no-retry"
    snapshots=[];bundles=[];candidate_count=0;reports=[]
    evaluation_started=time.monotonic()
    if reason is None and len(attempts)==3:
        try:
            for i in range(1,4):
                folder=root/f"round-{i:02d}";c1.verify(folder)
                snap=load_snapshot(folder/"snapshot.private.json")
                bundle=load_snapshot(folder/provenance.FILE_NAME)
                provenance.verify_bundle(bundle,snap)
                privacy.audit_candidate(load_snapshot(root/f"{folder.name}.public-candidate.json"))
                snapshots.append(snap);bundles.append(bundle);candidate_count+=1
                reports.append(load_snapshot(folder/"report.json"))
        except (OSError,ValueError,KeyError,TypeError,RuntimeError):
            reason="offline-review-failed";snapshots=[];bundles=[]
    gates,comparison=gate_results(snapshots,bundles,passed,candidate_count,now())
    if time.monotonic()-evaluation_started>60:
        reason="offline-validation-deadline"
        gates["EXP002-T06"]=gate("FAIL","offline-validation-deadline")
    disposition="STOPPED" if reason else ("FAIL" if any(g["status"]=="FAIL" for g in gates.values()) else "INCONCLUSIVE")
    summary={"status":disposition,"reason":reason,"attempts":attempts,"gates":gates,"comparison":comparison,
             "owner_qualified_acceptance":"PENDING","formal_execution":"ATTEMPTED" if attempts else "NOT RUN",
             "elapsed_fixture_seconds":sum(r.get("elapsed_ms",0) for r in fixtures)/1000,
             "offline_evaluation_seconds":round(time.monotonic()-evaluation_started,3)}
    if reports:
        latency=[r["elapsed_ms"] for r in reports]
        summary["resource_summary"]={"capture_elapsed_ms_min":min(latency),"capture_elapsed_ms_median":statistics.median(latency),
                                      "capture_elapsed_ms_max":max(latency),
                                      "sampled_host_peak_rss_bytes":max(r["host_monitor"]["sampled_peak_windows_tree_rss_bytes"] for r in reports),
                                      "sampled_guest_peak_rss_bytes":max(r["guest_monitor"]["sampled_peak_guest_tree_rss_bytes"] for r in reports)}
    c1.safe_write(root,"acceptance.json",summary)
    seal_tree(root)
    print(json.dumps(summary,indent=2,allow_nan=False))
    print("Evidence integrity: PASS");print("Formal run ID:",root.name)
    return 2 if disposition=="INCONCLUSIVE" else 1


if __name__=="__main__":
    sys.exit(main())
