"""Selective CSV parser and conservative identity reconciliation."""
import csv
import io
import re
from discovery import Fragment, Field, absent, label, number

UUID = re.compile(r"GPU-[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}", re.ASCII)
FIELDS = ("index", "uuid", "name", "driver_version", "memory.total", "memory.free", "utilization.gpu", "temperature.gpu")


def numeric(value, multiplier=1):
    if value in ("N/A", "[N/A]", "Not Supported", "[Not Supported]"):
        return absent("unsupported", "query-not-supported")
    return number(value, multiplier)


def percent(value):
    result = numeric(value)
    if result.status == "known" and result.value > 100:
        return absent("error", "out-of-range-percent")
    return result


def temperature(value):
    if value in ("N/A", "[N/A]", "Not Supported", "[Not Supported]"):
        return absent("unsupported", "query-not-supported")
    if re.fullmatch(r"-?[0-9]+", value):
        return Field(int(value))
    if re.fullmatch(r"-?[0-9]+\.[0-9]+", value):
        from math import isfinite
        parsed = float(value)
        if isfinite(parsed):
            return Field(parsed)
    return absent("error", "malformed-temperature")


def parse_csv(text):
    rows = list(csv.reader(io.StringIO(text), strict=True, skipinitialspace=True))
    result = []
    indexes = set()
    for row in rows:
        if len(row) != len(FIELDS):
            raise ValueError("unexpected NVIDIA field count")
        record = dict(zip(FIELDS, (x.strip() for x in row)))
        idx = number(record["index"])
        if idx.status != "known" or idx.value in indexes:
            raise ValueError("invalid or duplicate GPU index")
        indexes.add(idx.value)
        result.append(record)
    return sorted(result, key=lambda r: int(r["index"]))


def normalize(probe, scope_id, view, expected_gpu=False):
    """Do not invent device identity. A missing expected device is an unresolved slot."""
    if view not in ("host", "guest"):
        raise ValueError("invalid view")
    f = Fragment()
    pid = "nvidia-" + view
    rows = probe.data if probe.status == "known" else []
    if not isinstance(rows, list):
        raise ValueError("invalid parsed NVIDIA data")
    f.provider(pid, scope_id, probe)
    unresolved_slot = not rows and expected_gpu
    if unresolved_slot:
        rows = [None]
    for i, row in enumerate(rows, start=1):
        did = f"{view}-gpu-{i:03d}"
        device = {"id": did, "kind": "device", "parent_id": scope_id}
        if view == "guest" or unresolved_slot:
            device["backing_status"] = "unresolved"
        f.entities.append(device)
        software = did + "-driver"
        f.entities.append({"id": software, "kind": "software_component", "parent_id": did})
        if row is not None and UUID.fullmatch(row["uuid"]):
            f.private_device_ids[did] = row["uuid"].lower()
        for name, metric, category, unit, parser, target, target_scope in [
            ("name", "accelerator.model", "static", "string", label, did, "device"),
            ("memory.total", "accelerator.dedicated_memory_total_bytes", "static", "bytes", lambda x: numeric(x, 2**20), did, "device"),
            ("memory.free", "accelerator.dedicated_memory_free_bytes", "dynamic", "bytes", lambda x: numeric(x, 2**20), did, "device"),
            ("utilization.gpu", "accelerator.utilization_percent", "dynamic", "percent", percent, did, "device"),
            ("temperature.gpu", "accelerator.temperature_celsius", "dynamic", "celsius", temperature, did, "device"),
            ("driver_version", "software.driver_version", "static", "string", label, software, "software_component"),
        ]:
            value = parser(row[name]) if row else absent(probe.status if probe.status != "known" else "unknown", probe.reason or "device-not-enumerated")
            f.observe(target, target_scope, metric, category, unit, pid, probe, value, name,
                      "MiB" if name.startswith("memory.") else None)
        availability = Field("visible") if row else absent("unknown", "device-not-enumerated")
        f.observe(did, "device", "device.access", "constraint", "string", pid, probe, availability)
        f.observe(did, "device", "accelerator.vendor", "static", "string", pid, probe,
                  Field("NVIDIA") if row else absent())
        f.observe(did, "device", "accelerator.kind", "static", "string", pid, probe,
                  Field("gpu") if row else absent())
    return f


def reconcile(host, guest, same_host_confirmed=False):
    """Resolve only exact, unique private GPU UUIDs on independently confirmed host."""
    from collections import Counter
    from copy import deepcopy
    def known_total(fragment, device_id):
        values = [o["value"] for o in fragment.observations if o["subject_id"] == device_id and o["metric"] == "accelerator.dedicated_memory_total_bytes" and o["status"] == "known"]
        return values[0] if len(values) == 1 else None
    entities = deepcopy(guest.entities)
    host_ids = Counter(host.private_device_ids.values())
    guest_ids = Counter(guest.private_device_ids.values())
    reverse = {value: key for key, value in host.private_device_ids.items()}
    findings = []
    for entity in entities:
        if entity["kind"] != "device":
            continue
        uid = guest.private_device_ids.get(entity["id"])
        if same_host_confirmed and uid and host_ids[uid] == guest_ids[uid] == 1:
            entity.update(backing_status="resolved", backing_device_id=reverse[uid])
            host_total = known_total(host, reverse[uid])
            guest_total = known_total(guest, entity["id"])
            capacity_status = "unknown" if host_total is None or guest_total is None else ("consistent" if host_total == guest_total else "conflict")
            findings.append({"device_id": entity["id"], "status":"resolved", "basis":"unique-private-id-match", "capacity_status":capacity_status})
        else:
            findings.append({"device_id": entity["id"], "status":"unresolved", "basis":"insufficient-identity-evidence"})
    return entities, findings


def dedicated_capacity_summary(host, guest, findings):
    """Only aggregate unique observed physical GPU totals; never sum guest views."""
    ids = [e["id"] for e in host.entities if e["kind"] == "device"]
    guest_ids = [e["id"] for e in guest.entities if e["kind"] == "device"]
    if (not ids or {f["device_id"] for f in findings} != set(guest_ids)
            or any(f["status"] != "resolved" or f.get("capacity_status") != "consistent" for f in findings)
            or set(ids) != set(host.private_device_ids)
            or len(set(host.private_device_ids.values())) != len(ids)):
        return absent("unknown", "unresolved-or-conflicting-device-inventory")
    observed = {o["subject_id"]: o["value"] for o in host.observations
                if o["metric"] == "accelerator.dedicated_memory_total_bytes" and o["status"] == "known"}
    if set(observed) != set(ids):
        return absent("unknown", "incomplete-device-capacity")
    return Field(sum(observed.values()))
