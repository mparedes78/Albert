"""Normalize allowlisted CIM fields, based on EXP-001 T01 source selections."""
from discovery import Fragment, Field, absent, label, number, sourced


def sum_counts(rows, field):
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        return absent("error", "malformed-cim-rows")
    values = [number(r.get(field)) for r in rows]
    if any(f.status != "known" for f in values):
        return absent("unknown", "incomplete-cim-values")
    return Field(sum(f.value for f in values))


def architecture(rows):
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) for r in rows):
        return absent("error", "malformed-cim-rows")
    values = [r.get("Architecture") for r in rows]
    if any(type(v) is not int for v in values):
        return absent()
    if len(set(values)) != 1:
        return absent("conflict", "heterogeneous-architecture")
    names = {0: "x86", 5: "arm", 9: "x86_64", 12: "aarch64"}
    return Field(names[values[0]]) if values[0] in names else absent()


def normalize(probes, host_id="host-001"):
    f = Fragment(entities=[{"id": host_id, "kind": "physical_host"},
        {"id": "host-storage-001", "kind": "resource_pool", "resource_kind": "storage", "parent_id": host_id}])
    scopes = [
        ("cpu", host_id, "physical_host", [
            ("cpu.architecture", "static", "string", "rows", architecture),
            ("cpu.physical_cores", "static", "count", "rows", lambda x: sum_counts(x, "NumberOfCores")),
            ("cpu.logical_processors", "static", "count", "rows", lambda x: sum_counts(x, "NumberOfLogicalProcessors")),
        ]),
        ("memory", host_id, "physical_host", [
            ("memory.installed_bytes", "static", "bytes", "rows", lambda x: sum_counts(x, "Capacity")),
        ]),
        ("available", host_id, "physical_host", [
            ("memory.available_bytes", "dynamic", "bytes", "AvailableBytes", number),
        ]),
        ("os", host_id, "physical_host", [
            ("software.os_family", "static", "string", "family", label),
            ("software.os_version", "static", "string", "Version", label),
        ]),
        ("storage", "host-storage-001", "resource_pool", [
            ("storage.visible_total_bytes", "static", "bytes", "Size", number),
            ("storage.available_bytes", "dynamic", "bytes", "FreeSpace", number),
        ]),
    ]
    for name, subject, scope, metrics in scopes:
        probe = probes[name]
        pid = "windows-" + name
        f.provider(pid, host_id, probe)
        for metric, category, unit, source, parser in metrics:
            f.observe(subject, scope, metric, category, unit, pid, probe,
                      sourced(probe, parser, source), source)
    return f
