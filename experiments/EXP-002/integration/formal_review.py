"""Offline review primitives for EXP-002. No provider access or formal execution.

The rehearsal accepts injected callbacks and clocks. It is not a production
deadline/cancellation mechanism and must not be wired to live providers yet.
"""
from dataclasses import dataclass
from datetime import timedelta
import json
import math

import run_exp002 as c1
from validate_snapshot import freshness, utc

ROUNDS = 3
INTERVAL_SECONDS = 10
COLLECTION_LIMIT_SECONDS = 60
SNAPSHOT_LIMIT_BYTES = 2**20
EVIDENCE_LIMIT_BYTES = 30*2**20
GATES = tuple(f"EXP002-T{i:02}" for i in range(1, 8))


def pending_gates():
    return {gate: "NOT RUN" for gate in GATES}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def observation_key(ob):
    return ob["subject_id"], ob["provider_id"], ob["metric"]


def stable_projection(snapshot):
    # Compare only like-for-like static observations and graph structure.
    # Alias equality is necessary but does not prove physical identity.
    static = {}
    for ob in snapshot["observations"]:
        if ob["category"] == "static":
            static[observation_key(ob)] = canonical({
                key: ob.get(key) for key in
                ("scope", "unit", "status", "value", "reason_code", "source_field", "source_unit")
            })
    return (snapshot["node_id"], snapshot["execution_context_id"],
            {ent["id"]: canonical(ent) for ent in snapshot["entities"]}, static)


def check_snapshot(snapshot):
    try:
        if len(canonical(snapshot).encode("utf-8")) > SNAPSHOT_LIMIT_BYTES:
            return "snapshot-size-limit"
        if c1.validate(snapshot):
            return "schema-or-semantic-issues"
        if c1.status_summary(snapshot)[1]:
            return "missing-required-observations"
        if any(ob["status"] in ("error", "conflict") for ob in snapshot["observations"]):
            return "observation-error-or-conflict"
        hosts = [ent for ent in snapshot["entities"] if ent["kind"] == "physical_host"]
        if len(hosts) != 1:
            return "physical-host-count"
        if any(ent["kind"] == "device" and ent.get("backing_status") == "unresolved"
               for ent in snapshot["entities"]):
            return "unresolved-device"
        if utc(snapshot["collection_finished_at"]) - utc(snapshot["collection_started_at"]) > timedelta(seconds=COLLECTION_LIMIT_SECONDS):
            return "collection-window-limit"
    except (TypeError, ValueError, KeyError, OverflowError, RecursionError):
        return "invalid-snapshot"
    return None


def freshness_counts(snapshot, evaluation_time):
    if evaluation_time.utcoffset() != timedelta(0):
        raise ValueError("evaluation must use UTC")
    if evaluation_time < utc(snapshot["collection_finished_at"]):
        raise ValueError("evaluation precedes collection completion")
    counts = {"fresh": 0, "stale": 0, "not_known": 0}
    for ob in snapshot["observations"]:
        if ob["category"] != "dynamic":
            continue
        if ob["status"] != "known":
            counts["not_known"] += 1
        else:
            counts[freshness(ob, evaluation_time)] += 1
    return counts


def review_triplet(snapshots, evaluation_time):
    """Review shape and comparability, not evidence authenticity or formal gates."""
    result = {"kind": "offline-triplet-review-not-formal-execution",
              "formal_gates": pending_gates(), "issues": [], "freshness": [],
              "static_alias_comparison": "NOT EVALUATED",
              "physical_identity": "NOT EVALUATED"}
    if len(snapshots) != ROUNDS:
        result["issues"].append("expected-three-snapshots")
        return result
    for i, snapshot in enumerate(snapshots, 1):
        issue = check_snapshot(snapshot)
        if issue:
            result["issues"].append(f"round-{i}:{issue}")
    if result["issues"]:
        return result
    if len({s["snapshot_id"] for s in snapshots}) != ROUNDS:
        result["issues"].append("duplicate-snapshot-id")
    for previous, current in zip(snapshots, snapshots[1:]):
        elapsed = utc(current["collection_started_at"]) - utc(previous["collection_finished_at"])
        if elapsed < timedelta(seconds=INTERVAL_SECONDS):
            result["issues"].append("collection-spacing")
    projection = stable_projection(snapshots[0])
    equal = all(stable_projection(s) == projection for s in snapshots[1:])
    result["static_alias_comparison"] = "CONSISTENT" if equal else "DISCREPANCY"
    if not equal:
        result["issues"].append("static-or-topology-discrepancy")
    try:
        result["freshness"] = [
            {"round": i, "at_collection_end": freshness_counts(s, utc(s["collection_finished_at"])),
             "at_consumer_evaluation": freshness_counts(s, evaluation_time)}
            for i, s in enumerate(snapshots, 1)]
    except (ValueError, TypeError, AttributeError):
        result["issues"].append("invalid-evaluation-time")
    return result


@dataclass(frozen=True)
class RehearsalRecord:
    status: str
    evidence_bytes: int


def rehearse_fixture_schedule(collect_fixture, clock, wait, initial_evidence_bytes=0):
    """Exercise sequencing with synthetic callbacks only.

    Observe elapsed time after the mock call; real deadline/cancellation and
    bounded evidence writing must be enforced by the future live collector.
    """
    attempts = []
    total = initial_evidence_bytes
    result = {"kind": "fixture-schedule-not-formal-execution",
              "formal_gates": pending_gates(), "attempts": attempts,
              "status": "STOPPED", "reason": None}
    if type(total) is not int or not 0 <= total <= EVIDENCE_LIMIT_BYTES:
        result["reason"] = "initial-evidence-budget"
        return result
    previous_end = None
    for round_id in range(1, ROUNDS+1):
        if previous_end is not None:
            wait(INTERVAL_SECONDS)
        started = clock()
        if not math.isfinite(started) or (previous_end is not None and started-previous_end < INTERVAL_SECONDS):
            result["reason"] = "invalid-schedule-clock-or-spacing"
            break
        try:
            record = collect_fixture(round_id)
        except Exception:
            attempts.append({"round": round_id, "status": "CALLBACK-ERROR"})
            result["reason"] = "fixture-callback-error"
            break
        finished = clock()
        attempts.append({"round": round_id, "status": getattr(record, "status", "INVALID"),
                         "elapsed_seconds": finished-started})
        previous_end = finished
        if not math.isfinite(finished) or not 0 <= finished-started <= COLLECTION_LIMIT_SECONDS:
            result["reason"] = "collection-time-budget"
            break
        size = getattr(record, "evidence_bytes", None)
        if type(size) is not int or size < 0:
            result["reason"] = "invalid-evidence-size"
            break
        total += size
        if total > EVIDENCE_LIMIT_BYTES:
            result["reason"] = "aggregate-evidence-budget"
            break
        if not isinstance(record, RehearsalRecord) or record.status != "FIXTURE-PASS":
            result["reason"] = "fixture-not-passed"
            break
    else:
        result["status"] = "FIXTURE-SCHEDULE-PASS"
    result["evidence_bytes"] = total
    return result
