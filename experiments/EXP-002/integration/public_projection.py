"""Offline allowlisted public-review candidate; never publishes or exports remotely."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat
import shutil
import sys

import run_exp002 as c1
import private_provenance as provenance
from validate_snapshot import load_snapshot, validate

MIB=2**20
MARKER={"albertiq.public-review-candidate":True}
WITHHELD="privacy-value-withheld"
WITHHELD_REASON="privacy-reason-withheld"
VERSION_WITHHELD="public-version-withheld"
# Exact controlled vocabulary only. Unknown strings are withheld in their entirety.
LABELS={
    "cpu.architecture":{"x86","x86_64","arm","aarch64","riscv64","ppc64le"},
    "accelerator.kind":{"gpu","cpu","npu","tpu"},
    "accelerator.vendor":{"NVIDIA","AMD","Intel","Apple"},
    "accelerator.model":{"NVIDIA GeForce RTX 5070 Laptop GPU"},
    "software.os_family":{"Windows","Linux","Darwin","FreeBSD"},
    "device.access":{"visible","denied"},
    "backend.visibility":{"enumerated","not_enumerated"},
    "power.profile":{"balanced","high-performance","power-saver","custom-or-unknown"},
}
REASONS={"hidden-ancestor-limits","query-not-supported","not-reported",
         "provider-not-found","permission-denied","timeout","nonzero-exit",
         "controller-not-exposed","ancestor-limit-unresolved"}
NUMERIC_METRICS={
    "cpu.physical_cores","cpu.logical_processors","cpu.visible_processors",
    "memory.installed_bytes","memory.visible_total_bytes",
    "accelerator.dedicated_memory_total_bytes","storage.visible_total_bytes",
    "memory.available_bytes","accelerator.dedicated_memory_free_bytes",
    "accelerator.utilization_percent","storage.available_bytes",
    "cpu.utilization_percent","accelerator.temperature_celsius",
    "cpu.affinity_count","memory.current_charge_bytes","policy.reserve_bytes",
}
BOUND_METRICS={"memory.hard_limit_bytes","memory.swap_limit_bytes"}
ENTITY_LINKS=("parent_id","backing_host_id","backing_device_id","backing_pool_id")
BASE_OB_FIELDS=("metric","category","scope","unit","status","observed_at","provenance")


def permitted_value(metric,value):
    if metric in LABELS:
        return type(value) is str and value in LABELS[metric]
    if metric in NUMERIC_METRICS:
        return type(value) in (int,float)
    if metric=="software.backend_support_status":
        return type(value) is bool
    if metric in BOUND_METRICS:
        return type(value) is int or value=="unlimited"
    if metric=="cpu.quota":
        return value=="unlimited" or (type(value) is dict and set(value)=={"numerator","denominator"}
                                      and all(type(x) is int for x in value.values()))
    return False


def candidate(snapshot):
    """Rebuild by construction; never copy arbitrary metadata or extensions."""
    if validate(snapshot):
        raise ValueError("private-snapshot-invalid")
    entities={e["id"]:f"entity-{i:03d}" for i,e in enumerate(snapshot["entities"],1)}
    providers={p["id"]:f"provider-{i:03d}" for i,p in enumerate(snapshot["providers"],1)}
    references={p["id"]:f"evidence-{i:03d}" for i,p in enumerate(snapshot["providers"],1)}
    input_providers={p["id"]:p for p in snapshot["providers"]}
    result={
        "schema_version":"0.1.0-draft","snapshot_id":"snapshot-public-001","node_id":"node-public-001",
        "execution_context_id":entities[snapshot["execution_context_id"]],
        "collection_started_at":snapshot["collection_started_at"],
        "collection_finished_at":snapshot["collection_finished_at"],
        "entities":[],"providers":[],"observations":[],"extensions":deepcopy(MARKER),
    }
    for e in snapshot["entities"]:
        item={"id":entities[e["id"]],"kind":e["kind"]}
        for key in ENTITY_LINKS:
            if key in e: item[key]=entities[e[key]]
        for key in ("backing_status","resource_kind"):
            if key in e: item[key]=e[key]
        result["entities"].append(item)
    for p in snapshot["providers"]:
        result["providers"].append({
            "id":providers[p["id"]],"version":VERSION_WITHHELD,"status":p["status"],
            "scope":entities[p["scope"]],"started_at":p["started_at"],"finished_at":p["finished_at"],
            "evidence_ref":references[p["id"]],
        })
    redacted=0
    for ob in snapshot["observations"]:
        # The initial policy does not define a safe public representation for
        # arbitrary derivations/dependency identifiers. Stop instead of rewriting provenance.
        if ob["provenance"]=="derived":
            raise ValueError("derived-observation-needs-privacy-policy")
        if ob["evidence_ref"]!=input_providers[ob["provider_id"]]["evidence_ref"]:
            raise ValueError("private-reference-mismatch")
        item={k:ob[k] for k in BASE_OB_FIELDS}
        item.update(subject_id=entities[ob["subject_id"]],provider_id=providers[ob["provider_id"]],
                    evidence_ref=references[ob["provider_id"]],value=None)
        for key in ("valid_until","sample_interval_ms"):
            if key in ob: item[key]=ob[key]
        if ob["status"]=="known":
            if permitted_value(ob["metric"],ob["value"]):
                item["value"]=deepcopy(ob["value"])
            else:
                item.update(status="unknown",reason_code=WITHHELD)
                redacted+=1
        else:
            reason=ob["reason_code"]
            item["reason_code"]=reason if reason in REASONS else WITHHELD_REASON
        result["observations"].append(item)
    audit_candidate(result)
    return result,{"observation_count":len(result["observations"]),"withheld_known_values":redacted,
                   "provider_versions_withheld":len(result["providers"]),"privacy_review":"LOCAL-CANDIDATE-ONLY",
                   "owner_publication_approval":"PENDING","formal_gates":"NOT RUN"}


def audit_candidate(snapshot):
    """Independently reject fields outside the initial public-review policy."""
    if validate(snapshot):
        raise ValueError("candidate-schema-invalid")
    if snapshot["extensions"]!=MARKER or snapshot["snapshot_id"]!="snapshot-public-001" or snapshot["node_id"]!="node-public-001":
        raise ValueError("candidate-metadata-not-allowlisted")
    for i,e in enumerate(snapshot["entities"],1):
        if e["id"]!=f"entity-{i:03d}":
            raise ValueError("candidate-id-not-opaque")
    refs={}
    for i,p in enumerate(snapshot["providers"],1):
        if p["id"]!=f"provider-{i:03d}" or p["version"]!=VERSION_WITHHELD or p["evidence_ref"]!=f"evidence-{i:03d}":
            raise ValueError("candidate-provider-not-allowlisted")
        refs[p["id"]]=p["evidence_ref"]
    for ob in snapshot["observations"]:
        if any(k in ob for k in ("source_field","source_unit","derivation","dependencies")) or ob["provenance"]=="derived":
            raise ValueError("candidate-source-metadata-not-allowlisted")
        if refs[ob["provider_id"]]!=ob["evidence_ref"]:
            raise ValueError("candidate-reference-mismatch")
        if ob["status"]=="known":
            if "reason_code" in ob or not permitted_value(ob["metric"],ob["value"]):
                raise ValueError("candidate-value-not-allowlisted")
        elif ob["reason_code"] not in REASONS|{WITHHELD,WITHHELD_REASON}:
            raise ValueError("candidate-reason-not-allowlisted")
    return True


def private_dir(path):
    s=path.stat()
    if path.is_symlink() or not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode & 0o077:
        raise ValueError("private-directory-required")


def verify_input(run):
    private_dir(run)
    files={"snapshot.private.json","provider-extracts.private.json","report.json","manifest.json","SHA256SUMS"}
    if {p.name for p in run.iterdir()}!=files:
        raise ValueError("unexpected-evidence-contents")
    for path in run.iterdir():
        s=path.stat()
        if path.is_symlink() or not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077 or s.st_size>MIB:
            raise ValueError("private-evidence-file-invalid")
    c1.verify(run)
    snapshot=load_snapshot(run/"snapshot.private.json")
    report=load_snapshot(run/"report.json")
    if report.get("status")!="INTEGRATED-CAPTURE-PROBE-PASS" or report.get("formal_gates")!="NOT RUN":
        raise ValueError("diagnostic-not-passed")
    bundle=load_snapshot(run/provenance.FILE_NAME)
    provenance.verify_bundle(bundle,snapshot)
    return snapshot


def local_review(run_id,root):
    if not re.fullmatch(r"c2-integrated-[0-9]{8}T[0-9]{12}Z",run_id):
        raise ValueError("invalid-diagnostic-id")
    # Fixed source directory, fixed local destination; no arbitrary path argument.
    source_root=root/"c2-integrated"
    if source_root.is_symlink(): raise ValueError("unexpected-source-symlink")
    source=source_root/run_id
    if source.is_symlink(): raise ValueError("unexpected-source-symlink")
    snap=verify_input(source)
    public,review=candidate(snap)
    if c1.strict_int(shutil.disk_usage(root).free)<c1.MIN_DISK:
        raise ValueError("evidence-disk-reserve")
    destination=root/"privacy-review"
    destination.mkdir(mode=0o700,exist_ok=True)
    private_dir(destination)
    run=destination/("review-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    run.mkdir(mode=0o700,exist_ok=False)
    old_umask=os.umask(0o077)
    try:
        c1.safe_write(run,"snapshot.public-candidate.json",public)
        c1.safe_write(run,"review.json",review)
        c1.seal(run);c1.verify(run)
    finally:
        os.umask(old_umask)
    return review,run.name


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-diagnostic",required=True)
    args=parser.parse_args()
    os.umask(0o077)
    try:
        review,run_id=local_review(args.review_diagnostic,Path.home()/"AlbertIQ"/"evidence"/"EXP-002")
    except (OSError,ValueError,TypeError,KeyError,RuntimeError,RecursionError):
        print("STOPPED: local privacy review failed; inspect locally. No data exported.")
        return 1
    print(json.dumps(review,indent=2));print("Candidate integrity: PASS");print("Privacy review ID:",run_id)
    return 0


if __name__=="__main__":
    sys.exit(main())
