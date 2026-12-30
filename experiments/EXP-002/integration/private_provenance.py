"""C2.2C-B1 private source-extract retention, replay and identity review.

Not a public exporter. Provider-native raw streams and exact executable
versions/hashes are not established by retaining parsed source extracts.
"""
import json
import os
from pathlib import Path
import platform
import re
import provider_versions as versions
import stat

import run_exp002 as c1
import nvidia_adapter as nvidia
import linux_adapter as linux
import windows_adapter as windows
from discovery import Field, Probe, stamp
from validate_snapshot import utc

FILE_NAME = "provider-extracts.private.json"
WIN = {"cpu": {"rows"}, "memory": {"rows"}, "available": {"AvailableBytes"},
       "os": {"family", "Version"}, "storage": {"Size", "FreeSpace"}}
GUEST = {"cpu": {"Architecture:", "CPU(s):"}, "memory": {"MemTotal", "MemAvailable"},
         "features": {"features"}, "os": {"family", "version", "kernel"},
         "affinity": {"count"}, "cgroup": {"cpu", "memory", "swap", "charge"},
         "storage": {"total", "available"}}
VERSION_PENDING = ["windows-cim-provider", "host-nvidia-smi-executable",
                   "guest-nvidia-smi-executable", "guest-lscpu-executable",
                   "provider-executable-hashes"]


def selected(data, keys):
    if not isinstance(data, dict):
        raise ValueError("source-extract-not-object")
    if set(data)-keys:
        raise ValueError("source-extract-unexpected-fields")
    return data


def encode(value):
    if isinstance(value, Field):
        return {"$field": {"value": encode(value.value), "status": value.status, "reason": value.reason}}
    if isinstance(value, dict):
        if "$field" in value:
            raise ValueError("reserved-source-key")
        return {k: encode(v) for k,v in value.items()}
    if isinstance(value, list):
        return [encode(v) for v in value]
    if value is None or type(value) in (str, bool, int, float):
        return value
    raise ValueError("unsupported-source-value")


def decode(value):
    if isinstance(value, dict):
        if "$field" in value:
            if set(value) != {"$field"} or set(value["$field"]) != {"value","status","reason"}:
                raise ValueError("invalid-source-field")
            f = value["$field"]
            return Field(decode(f["value"]), f["status"], f["reason"])
        return {k: decode(v) for k,v in value.items()}
    if isinstance(value, list):
        return [decode(v) for v in value]
    return value


def check_rows(data, keys):
    if not isinstance(data, list):
        raise ValueError("source-extract-not-rows")
    for row in data:
        selected(row, keys)
    return data


def source_data(pid, data):
    if data is None:
        return None
    if pid.startswith("windows-"):
        name = pid.removeprefix("windows-")
        selected(data, WIN[name])
        if name in ("cpu","memory"):
            keys = {"Architecture","NumberOfCores","NumberOfLogicalProcessors"} if name=="cpu" else {"Capacity"}
            check_rows(data["rows"], keys)
    elif pid.startswith("linux-"):
        selected(data, GUEST[pid.removeprefix("linux-")])
    elif pid in ("nvidia-host", "nvidia-guest"):
        check_rows(data, set(nvidia.FIELDS))
    else:
        raise ValueError("unexpected-provider")
    return data


def packed(pid, probe):
    return {"provider_id": pid, "started_at": stamp(probe.started),
            "finished_at": stamp(probe.finished), "status": probe.status,
            "reason": probe.reason, "version": probe.version,
            "extract": encode(source_data(pid, probe.data))}


def unpack(record):
    if set(record) != {"provider_id","started_at","finished_at","status","reason","version","extract"}:
        raise ValueError("invalid-source-record")
    pid = record["provider_id"]
    return Probe(source_data(pid, decode(record["extract"])), utc(record["started_at"]),
                 utc(record["finished_at"]), record["status"], record["reason"], record["version"])


def host_probe(entry, gpu=False, version="native-provider-version-unverified"):
    return Probe(nvidia.parse_csv(entry["raw"]) if gpu else json.loads(entry["raw"]),
                 utc(entry["started"]), utc(entry["finished"]),
                 version=version)


def build_bundle(result, guest, snapshot, nvml_version, guest_versions=None):
    records = {}
    optional_versions = {}
    host_version = "native-provider-version-unverified"
    pending = VERSION_PENDING.copy()
    if guest_versions is not None:
        if set(guest_versions)!={"guest_lscpu","guest_nvidia_smi"} or not result.get("host_nvidia_cli_version"):
            raise ValueError("version-inventory-incomplete")
        optional_versions = {**guest_versions,"host_nvidia_smi":result["host_nvidia_cli_version"]}
        host_version = "nvidia-smi-"+optional_versions["host_nvidia_smi"]["value"]
        pending = ["windows-cim-provider", "provider-executable-hashes"]
    for name in WIN:
        pid = "windows-"+name
        records[pid+"-evidence"] = packed(pid, host_probe(result["probes"][name]))
    for name, probe in guest[0].items():
        pid = "linux-"+name
        records[pid+"-evidence"] = packed(pid, probe)
    records["nvidia-host-evidence"] = packed("nvidia-host", host_probe(result["probes"]["nvidia"], True, host_version))
    records["nvidia-guest-evidence"] = packed("nvidia-guest", guest[1])
    return {
        "kind": "private-source-extracts-not-raw-streams",
        "snapshot_id": snapshot["snapshot_id"],
        "records": records,
        "post_host_gpu": packed("nvidia-host", host_probe(result["probes"]["post_nvidia"], True, host_version)),
        "version_inventory": {
            "windows_powershell_runtime": result["host_context"].get("powershell_version"),
            "guest_kernel": guest[0]["os"].data.get("kernel"),
            "guest_python_runtime": platform.python_version(),
            "guest_nvml_library_reported_version": nvml_version,
            "exact_provider_versions_or_hashes_pending": pending,
            "selected_cli_versions": optional_versions,
        },
        "limitations": ["guest extracts are parsed source values, not complete raw source streams",
                        "exact provider executable identity and versions remain pending"],
    }


def gpu_tokens(bundle):
    """Private exact UUID/capacity pairs; never return these in public summaries."""
    pairs = []
    for record in (bundle["records"]["nvidia-host-evidence"],
                   bundle["records"]["nvidia-guest-evidence"], bundle["post_host_gpu"]):
        rows = unpack(record).data
        identity = {}
        for row in rows:
            token = row["uuid"].lower()
            if not nvidia.UUID.fullmatch(row["uuid"]) or token in identity:
                raise ValueError("private-gpu-identity-unresolved")
            capacity = nvidia.numeric(row["memory.total"], 2**20)
            if capacity.status != "known" or capacity.value <= 0:
                raise ValueError("private-gpu-capacity-unresolved")
            identity[token] = capacity.value
        if not identity:
            raise ValueError("private-gpu-identity-empty")
        pairs.append(identity)
    if not pairs[0] == pairs[1] == pairs[2]:
        raise ValueError("private-gpu-identity-or-capacity-conflict")
    return pairs[0]


def verify_bundle(bundle, snapshot):
    """Re-normalize retained inputs; compare all contract observations and entities."""
    if bundle["kind"] != "private-source-extracts-not-raw-streams" or bundle["snapshot_id"] != snapshot["snapshot_id"]:
        raise ValueError("source-bundle-snapshot-mismatch")
    if c1.validate(snapshot):
        raise ValueError("source-bundle-invalid-snapshot")
    by_ref = {p["evidence_ref"]:p for p in snapshot["providers"]}
    if len(by_ref)!=len(snapshot["providers"]) or set(by_ref)!=set(bundle["records"]):
        raise ValueError("source-bundle-reference-coverage")
    probes = {}
    for ref, provider in by_ref.items():
        record = bundle["records"][ref]
        if record["provider_id"] != provider["id"] or ref != provider["id"]+"-evidence":
            raise ValueError("source-bundle-provider-mismatch")
        if any(record[k] != provider[k] for k in ("started_at","finished_at","status","version")):
            raise ValueError("source-bundle-provenance-mismatch")
        probes[provider["id"]]=unpack(record)
    for ob in snapshot["observations"]:
        if ob["evidence_ref"] not in by_ref or by_ref[ob["evidence_ref"]]["id"]!=ob["provider_id"]:
            raise ValueError("source-bundle-observation-reference")
    inventory=bundle["version_inventory"]["selected_cli_versions"]
    if inventory:
        bindings={"guest_lscpu":("linux-cpu","util-linux-lscpu-"),
                  "guest_nvidia_smi":("nvidia-guest","nvidia-smi-"),
                  "host_nvidia_smi":("nvidia-host","nvidia-smi-")}
        if set(inventory)!=set(bindings):
            raise ValueError("version-inventory-incomplete")
        for key,(pid,prefix) in bindings.items():
            entry=inventory[key]
            if set(entry)!={"value","started","finished","continuity"} or not re.fullmatch(versions.VERSION,entry["value"]) or entry["continuity"]!="file-stat-checked":
                raise ValueError("version-inventory-record-invalid")
            if not utc(snapshot["collection_started_at"])<=utc(entry["started"])<=utc(entry["finished"])<=utc(snapshot["collection_finished_at"]):
                raise ValueError("version-inventory-window")
            if probes[pid].version!=prefix+entry["value"]:
                raise ValueError("version-inventory-binding-mismatch")
        if unpack(bundle["post_host_gpu"]).version != probes["nvidia-host"].version:
            raise ValueError("version-inventory-host-post-mismatch")
    elif any(p.version.startswith(("nvidia-smi-","util-linux-lscpu-")) and re.search(r"\d$",p.version) for p in probes.values()):
        raise ValueError("version-inventory-missing")
    gpu_tokens(bundle)
    win = {k:probes["windows-"+k] for k in WIN}
    guest = {k:probes["linux-"+k] for k in GUEST}
    reconstructed, findings, capacity = c1.assemble(
        windows.normalize(win), linux.normalize(guest),
        nvidia.normalize(probes["nvidia-host"],"host-001","host",True),
        nvidia.normalize(probes["nvidia-guest"],"guest-001","guest",True), True,
        snapshot["snapshot_id"], utc(snapshot["collection_started_at"]),
        utc(snapshot["collection_finished_at"]))
    for key in ("schema_version","node_id","execution_context_id","entities","providers","observations"):
        # Normalize list ordering via stable keys; retain original values and types.
        expected, actual = snapshot[key], reconstructed[key]
        if isinstance(expected,list):
            expected = sorted(json.dumps(v, sort_keys=True, allow_nan=False) for v in expected)
            actual = sorted(json.dumps(v, sort_keys=True, allow_nan=False) for v in actual)
        if expected != actual:
            raise ValueError("source-bundle-replay-mismatch")
    if capacity.status!="known":
        raise ValueError("source-bundle-capacity-unresolved")
    return {"reference_count":len(by_ref), "observation_count":len(snapshot["observations"]),
            "source_extract_replay":"PASS", "same_capture_gpu_identity":"CONSISTENT",
            "exact_provider_versions":"PENDING"}


def compare_private_gpu_identity(bundles):
    """Compare independently verified bundles; no private token in the result."""
    try:
        if len(bundles) != 3 or len({b["snapshot_id"] for b in bundles}) != 3:
            return "INCONCLUSIVE"
        values = [gpu_tokens(b) for b in bundles]
    except (ValueError, TypeError, KeyError):
        return "INCONCLUSIVE"
    return "CONSISTENT" if values[0] == values[1] == values[2] else "CONFLICT"


def write_private_bundle(folder, bundle):
    folder = Path(folder)
    info = folder.stat()
    if folder.is_symlink() or not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("private-evidence-directory-permissions")
    # Existing bounded/exclusive writer; require umask to prevent group/world reads.
    old = os.umask(0o077)
    try:
        c1.safe_write(folder, FILE_NAME, bundle)
    finally:
        os.umask(old)
    if (folder/FILE_NAME).stat().st_mode & 0o077:
        raise ValueError("private-evidence-file-permissions")
