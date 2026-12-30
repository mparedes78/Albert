"""Linux native source parsers. No commands are invoked on import."""
import json
import re
from pathlib import PurePosixPath
from discovery import Fragment, Field, absent, label, number, sourced

KIB = 1024


def parse_meminfo(text):
    fields = {}
    for line in text.splitlines():
        m = re.fullmatch(r"(MemTotal|MemAvailable):\s+([0-9]+)\s+kB\s*", line)
        if m:
            name, value = m.groups()
            fields[name] = absent("error", "duplicate-key") if name in fields else number(value, KIB)
    return fields


def parse_cpuinfo(text):
    # Use the intersection of per-visible-processor feature sets, not their union.
    blocks = [b for b in re.split(r"\n\s*\n", text.strip()) if b.strip()]
    flags = []
    for block in blocks:
        rows = [line.split(":", 1) for line in block.splitlines() if ":" in line]
        if not any(k.strip() == "processor" for k, _ in rows):
            continue
        values = [v for k, v in rows if k.strip() in ("flags", "Features")]
        if len(values) != 1:
            return absent("unknown", "incomplete-processor-features")
        flags.append(set(values[0].split()))
    return Field(sorted(set.intersection(*flags))) if flags else absent()


def parse_lscpu(text):
    data = json.loads(text)
    if not isinstance(data, dict) or not isinstance(data.get("lscpu"), list):
        raise ValueError("unexpected lscpu structure")
    wanted = {"Architecture:", "CPU(s):"}
    result = {}
    for row in data["lscpu"]:
        if not isinstance(row, dict):
            raise ValueError("malformed lscpu row")
        key = row.get("field")
        if key in wanted:
            if key in result:
                raise ValueError("duplicate lscpu field")
            result[key] = row.get("data")
    return result


def parse_bound(text):
    if text is None:
        return absent("unsupported", "controller-not-exposed")
    if text.strip() == "max":
        return Field("unlimited")
    return number(text.strip())


def parse_quota(text):
    if text is None:
        return absent("unsupported", "controller-not-exposed")
    parts = text.split()
    if len(parts) != 2:
        return absent("error", "malformed-cpu-max")
    quota, period = parts
    p = number(period)
    if p.status != "known" or p.value == 0:
        return absent("error", "invalid-cpu-period")
    if quota == "max":
        return Field("unlimited")
    q = number(quota)
    if q.status != "known" or q.value == 0:
        return absent("error", "invalid-cpu-quota")
    from fractions import Fraction
    rate = Fraction(q.value, p.value)
    return Field({"numerator": rate.numerator, "denominator": rate.denominator})


def conservative_limit(fields, quota=False):
    """Effective ceiling considering all visible ancestor limits, not headroom."""
    from fractions import Fraction
    if not fields:
        return absent("unknown", "hierarchy-empty")
    if any(f.status != "known" for f in fields):
        return absent("unknown", "ancestor-limit-unresolved")
    finite = [f.value for f in fields if f.value != "unlimited"]
    if not finite:
        return Field("unlimited")
    if quota:
        return Field(min(finite, key=lambda v: Fraction(v["numerator"], v["denominator"])))
    return Field(min(finite))


def cgroup_location(cgroup_text, mountinfo):
    """Resolve unified cgroup v2 membership within the visible mount root."""
    candidates = [line.split(":", 2)[2] for line in cgroup_text.splitlines() if line.startswith("0::")]
    if len(candidates) != 1:
        return None
    member = PurePosixPath(candidates[0])
    if not member.is_absolute() or ".." in member.parts:
        raise ValueError("invalid cgroup membership")
    matches = []
    for line in mountinfo.splitlines():
        left, sep, right = line.partition(" - ")
        if not sep or right.split()[:1] != ["cgroup2"]:
            continue
        fields = left.split()
        if len(fields) < 6:
            raise ValueError("malformed mountinfo")
        # Refuse uncertain escaped paths instead of guessing their backing.
        if "\\" in fields[3] or "\\" in fields[4]:
            continue
        root, mount = map(PurePosixPath, fields[3:5])
        if not root.is_absolute() or not mount.is_absolute() or ".." in root.parts or ".." in mount.parts:
            continue
        if member.is_relative_to(root):
            matches.append((len(root.parts), mount, mount / member.relative_to(root), root))
    if not matches:
        return None
    matches.sort(key=lambda item: item[0], reverse=True)
    if len(matches) > 1 and matches[0][0] == matches[1][0] and matches[0] != matches[1]:
        raise ValueError("ambiguous cgroup mount")
    _, mount, leaf, root = matches[0]
    return mount, leaf, root


def parse_cgroup_hierarchy(levels, complete=True):
    """Input is leaf-first dictionaries with exact controller field values."""
    if not levels:
        return {key: absent("unknown", "hierarchy-unresolved") for key in ("cpu", "memory", "swap", "charge")}
    charge_value = levels[0].get("memory.current")
    charge = number(charge_value.strip()) if isinstance(charge_value, str) else absent()
    if not complete:
        result = {key: absent("unknown", "hidden-ancestor-limits") for key in ("cpu", "memory", "swap")}
    else:
        result = {
            "cpu": conservative_limit([parse_quota(l.get("cpu.max")) for l in levels], quota=True),
            "memory": conservative_limit([parse_bound(l.get("memory.max")) for l in levels]),
            "swap": conservative_limit([parse_bound(l.get("memory.swap.max")) for l in levels]),
        }
    result["charge"] = charge
    return result


def normalize(probes, host_id="host-001", context_id="guest-001"):
    """Normalize explicitly supplied probe records; no hardware access."""
    f = Fragment(entities=[
        {"id": context_id, "kind": "execution_context", "backing_host_id": host_id, "backing_status": "resolved"},
        {"id": "guest-storage-001", "kind": "resource_pool", "resource_kind": "storage",
         "parent_id": context_id, "backing_status": "unresolved"},
    ])
    specs = [
        ("cpu", context_id, "execution_context", [
            ("cpu.architecture", "static", "string", "Architecture:", label),
            ("cpu.visible_processors", "static", "count", "CPU(s):", number),
        ]),
        ("features", context_id, "execution_context", [
            ("cpu.isa_features", "static", "string_list", "features", lambda x: absent() if x is None else Field(x)),
        ]),
        ("memory", context_id, "execution_context", [
            ("memory.visible_total_bytes", "static", "bytes", "MemTotal", number),
            ("memory.available_bytes", "dynamic", "bytes", "MemAvailable", number),
        ]),
        ("os", context_id, "execution_context", [
            ("software.os_family", "static", "string", "family", label),
            ("software.os_version", "static", "string", "version", label),
            ("software.kernel_version", "static", "string", "kernel", label),
        ]),
        ("affinity", context_id, "execution_context", [
            ("cpu.affinity_count", "constraint", "count", "count", number),
        ]),
        ("cgroup", context_id, "execution_context", [
            ("cpu.quota", "constraint", "cores", "cpu", lambda x: absent()),
            ("memory.hard_limit_bytes", "constraint", "bytes", "memory", lambda x: absent()),
            ("memory.swap_limit_bytes", "constraint", "bytes", "swap", lambda x: absent()),
            ("memory.current_charge_bytes", "constraint", "bytes", "charge", lambda x: absent()),
        ]),
        ("storage", "guest-storage-001", "resource_pool", [
            ("storage.visible_total_bytes", "static", "bytes", "total", number),
            ("storage.available_bytes", "dynamic", "bytes", "available", number),
        ]),
    ]
    for name, subject, scope, metrics in specs:
        probe = probes[name]
        pid = "linux-" + name
        f.provider(pid, context_id, probe)
        for metric, category, unit, source, parser in metrics:
            f.observe(subject, scope, metric, category, unit, pid, probe,
                      sourced(probe, parser, source), source,
                      "KiB" if name == "memory" else None)
    return f
