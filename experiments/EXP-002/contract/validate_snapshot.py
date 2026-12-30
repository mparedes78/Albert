"""Offline schema and semantic validation. No provider probes or networking."""
import argparse
import json
import math
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError:
    raise SystemExit("Required existing dependency jsonschema missing; stop for owner review.")

ROOT = Path(__file__).resolve().parent
MAX_BYTES = 1048576
SCHEMA = json.loads((ROOT / "node-capability.schema.json").read_text())
Draft202012Validator.check_schema(SCHEMA)
FORMAT_CHECKER = FormatChecker()
UTC_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?Z")


@FORMAT_CHECKER.checks("date-time", raises=(ValueError, OverflowError))
def check_utc_timestamp(value):
    # Explicit check even when jsonschema optional format dependencies are absent.
    # Contract accepts UTC Z and up to six fractional digits; leap seconds excluded.
    if not isinstance(value, str):
        return True
    if not UTC_PATTERN.fullmatch(value):
        return False
    datetime.fromisoformat(value.replace("Z", "+00:00"))
    return True


VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FORMAT_CHECKER)
TARGETS = {"backing_host_id": "physical_host", "backing_device_id": "device", "backing_pool_id": "resource_pool"}


def utc(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def freshness(observation, evaluation_time):
    if observation["category"] != "dynamic":
        return "not_applicable"
    return "stale" if evaluation_time >= utc(observation["valid_until"]) else "fresh"


def validate(snapshot):
    """Return deterministic error messages; schema errors precede semantics."""
    errors = []
    def finite(value):
        if isinstance(value, float):
            return math.isfinite(value)
        if isinstance(value, dict):
            return all(finite(v) for v in value.values())
        if isinstance(value, list):
            return all(finite(v) for v in value)
        return True
    if not finite(snapshot):
        return ["nonfinite numeric value"]
    errors = [f"{'/'.join(map(str, e.absolute_path))}: {e.message}"
              for e in VALIDATOR.iter_errors(snapshot)]
    if errors:
        return sorted(errors)
    entities = {e["id"]: e for e in snapshot["entities"]}
    providers = {p["id"]: p for p in snapshot["providers"]}
    if len(entities) != len(snapshot["entities"]):
        errors.append("duplicate entity ID")
    if len(providers) != len(snapshot["providers"]):
        errors.append("duplicate provider ID")
    context = entities.get(snapshot["execution_context_id"], {})
    if context.get("kind") != "execution_context":
        errors.append("invalid active execution context")
    start = utc(snapshot["collection_started_at"])
    end = utc(snapshot["collection_finished_at"])
    if end < start:
        errors.append("collection timestamp order")
    edges = {}
    for key, ent in entities.items():
        edges[key] = []
        refs = [f for f in TARGETS if f in ent]
        expected = {"execution_context": "backing_host_id", "device": "backing_device_id", "resource_pool": "backing_pool_id"}.get(ent["kind"])
        if any(f != expected for f in refs):
            errors.append(f"{key}: invalid backing relation")
        if ent["kind"] == "execution_context" and expected not in ent and ent.get("backing_status") != "unresolved":
            errors.append(f"{key}: missing host backing")
        if ent.get("backing_status") == "resolved" and not refs:
            errors.append(f"{key}: resolved backing missing")
        if ent.get("backing_status") in ("unresolved", "not_applicable") and refs:
            errors.append(f"{key}: contradictory backing status")
        if ent["kind"] == "resource_pool" and "resource_kind" not in ent:
            errors.append(f"{key}: missing resource kind")
        for field in ["parent_id", *TARGETS]:
            if field in ent:
                target = ent[field]
                if target not in entities or target == key:
                    errors.append(f"{key}: invalid {field}")
                elif field in TARGETS and entities[target]["kind"] != TARGETS[field]:
                    errors.append(f"{key}: incompatible {field}")
                else:
                    edges[key].append(target)
    visiting, visited = set(), set()
    def visit(key):
        if key in visiting:
            return False
        if key in visited:
            return True
        visiting.add(key)
        good = all(visit(target) for target in edges[key])
        visiting.remove(key)
        visited.add(key)
        return good
    if not all(visit(key) for key in edges):
        errors.append("entity relationship cycle")
    for p in providers.values():
        if p["scope"] not in entities:
            errors.append(f"{p['id']}: provider scope missing")
        if not start <= utc(p["started_at"]) <= utc(p["finished_at"]) <= end:
            errors.append(f"{p['id']}: provider timestamp order/window")
    values = {}
    for i, ob in enumerate(snapshot["observations"]):
        subject = entities.get(ob["subject_id"], {})
        if subject.get("kind") != ob["scope"]:
            errors.append(f"observation {i}: subject scope mismatch")
        provider = providers.get(ob["provider_id"])
        ts = utc(ob["observed_at"])
        if not provider:
            errors.append(f"observation {i}: missing provider")
        elif not utc(provider["started_at"]) <= ts <= utc(provider["finished_at"]):
            errors.append(f"observation {i}: outside provider window")
        if not start <= ts <= end:
            errors.append(f"observation {i}: outside collection window")
        if ob["category"] == "dynamic" and utc(ob["valid_until"]) != ts + timedelta(seconds=30):
            errors.append(f"observation {i}: invalid freshness deadline")
        k = (ob["subject_id"], ob["provider_id"], ob["metric"])
        if k in values:
            errors.append(f"observation {i}: duplicate provider metric")
        if ob["status"] == "known":
            values[k] = ob["value"]
        else:
            values[k] = None
    # Compare same source and subject, not installed vs visible or guest vs host.
    pairs = {"memory.available_bytes": "memory.visible_total_bytes",
             "storage.available_bytes": "storage.visible_total_bytes",
             "accelerator.dedicated_memory_free_bytes": "accelerator.dedicated_memory_total_bytes"}
    for (subject, provider, metric), value in values.items():
        total_metric = pairs.get(metric)
        if total_metric:
            total = values.get((subject, provider, total_metric))
            if isinstance(value, int) and isinstance(total, int) and value > total:
                errors.append(f"{subject}: {metric} exceeds comparable total")
    return sorted(set(errors))


def load_snapshot(path):
    with path.open("rb") as handle:
        data = handle.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("snapshot exceeds 1 MiB")
    def unique(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON key: " + key)
            result[key] = value
        return result
    def invalid(token):
        raise ValueError("invalid JSON constant: " + token)
    return json.loads(data, object_pairs_hook=unique, parse_constant=invalid)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        errors = validate(load_snapshot(args.snapshot))
    except (ValueError, OSError, RecursionError) as exc:
        errors = [str(exc)]
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    print("PASS: structural and semantic checks (not hardware acceptance)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
