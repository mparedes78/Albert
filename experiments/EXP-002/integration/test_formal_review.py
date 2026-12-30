"""Offline formal-review fixtures; no providers, hardware or real sleeping."""
from copy import deepcopy
from datetime import timedelta, timezone
import unittest

import formal_review as f
import test_c22b_capture as capture_tests
from discovery import stamp
from validate_snapshot import utc


class Clock:
    def __init__(self):
        self.now = 0
    def __call__(self):
        return self.now
    def wait(self, seconds):
        self.now += seconds


def snapshot_triplet():
    fixture = capture_tests.SnapshotTests()
    fixture.setUp()
    import run_capture_c22b as capture
    base, summary = capture.assemble_snapshot(fixture.result, fixture.guest, 'C:')
    assert summary["schema_issue_count"] == 0
    snapshots = []
    for i in range(3):
        s = deepcopy(base)
        s["snapshot_id"] = f"fixture-round-{i+1}"
        delta = timedelta(seconds=i*20)
        for obj, keys in [(s, ("collection_started_at", "collection_finished_at"))] + [
                (p, ("started_at", "finished_at")) for p in s["providers"]] + [
                (ob, ("observed_at", "valid_until")) for ob in s["observations"]]:
            for key in keys:
                if key in obj:
                    obj[key] = stamp(utc(obj[key])+delta)
        snapshots.append(s)
    return snapshots


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.samples = snapshot_triplet()
        self.evaluation = utc(self.samples[-1]["collection_finished_at"])
    def review(self):
        return f.review_triplet(self.samples, self.evaluation)
    def test_consistent_triplet(self):
        r = self.review()
        self.assertEqual([], r["issues"])
        self.assertEqual("CONSISTENT", r["static_alias_comparison"])
        self.assertEqual("NOT EVALUATED", r["physical_identity"])
        self.assertEqual(f.pending_gates(), r["formal_gates"])
    def test_previous_observations_expire(self):
        r = self.review()["freshness"]
        self.assertGreater(r[0]["at_consumer_evaluation"]["stale"], 0)
        self.assertEqual(0, r[-1]["at_consumer_evaluation"]["stale"])
    def test_freshness_boundary(self):
        s = self.samples[0]
        end = utc(s["collection_finished_at"])
        self.assertEqual(0, f.freshness_counts(s, end+timedelta(seconds=30))["fresh"])
    def test_future_evaluation_rejected(self):
        self.evaluation -= timedelta(seconds=100)
        self.assertIn("invalid-evaluation-time", self.review()["issues"])
    def test_wrong_count(self):
        self.samples.pop()
        self.assertIn("expected-three-snapshots", self.review()["issues"])
    def test_duplicate_id(self):
        self.samples[1]["snapshot_id"] = self.samples[0]["snapshot_id"]
        self.assertIn("duplicate-snapshot-id", self.review()["issues"])
    def test_overlap(self):
        self.samples[1], self.samples[0] = self.samples[0], self.samples[1]
        self.assertIn("collection-spacing", self.review()["issues"])
    def test_static_change(self):
        ob = next(o for o in self.samples[1]["observations"] if o["metric"] == "cpu.physical_cores")
        ob["value"] += 1
        self.assertIn("static-or-topology-discrepancy", self.review()["issues"])
    def test_dynamic_change_allowed(self):
        ob = next(o for o in self.samples[1]["observations"] if o["metric"] == "accelerator.dedicated_memory_free_bytes")
        ob["value"] -= 1
        self.assertEqual([], self.review()["issues"])
    def test_invalid_snapshot(self):
        self.samples[0]["snapshot_id"] = "INVALID"
        self.assertIn("round-1:schema-or-semantic-issues", self.review()["issues"])
    def test_unknown_constraint_not_fabricated(self):
        ob = next(o for o in self.samples[0]["observations"] if o["metric"] == "cpu.quota")
        ob.update(status="unknown", value=None, reason_code="hidden-ancestor-limits")
        self.assertEqual([], self.review()["issues"])
    def test_oversized_snapshot(self):
        self.samples[0]["extensions"]["albertiq.synthetic"] = "x"*(2**20)
        self.assertIn("round-1:snapshot-size-limit", self.review()["issues"])


class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.calls = []
    def collect(self, round_id):
        self.calls.append((round_id, self.clock.now))
        self.clock.wait(4)
        return f.RehearsalRecord("FIXTURE-PASS", 1024)
    def test_three_no_retry(self):
        r = f.rehearse_fixture_schedule(self.collect, self.clock, self.clock.wait)
        self.assertEqual([(1,0),(2,14),(3,28)], self.calls)
        self.assertEqual("FIXTURE-SCHEDULE-PASS", r["status"])
        self.assertEqual(f.pending_gates(), r["formal_gates"])
    def test_failed_round_stops(self):
        def collect(i):
            self.calls.append(i)
            return f.RehearsalRecord("STOPPED" if i==2 else "FIXTURE-PASS", 32)
        r = f.rehearse_fixture_schedule(collect, self.clock, self.clock.wait)
        self.assertEqual([1,2], self.calls)
        self.assertEqual("fixture-not-passed", r["reason"])
        self.assertEqual(64, r["evidence_bytes"])
    def test_budget_aggregate(self):
        r = f.rehearse_fixture_schedule(self.collect, self.clock, self.clock.wait, f.EVIDENCE_LIMIT_BYTES-1024)
        self.assertEqual("aggregate-evidence-budget", r["reason"])
        self.assertEqual(2, len(self.calls))
    def test_deadline_observed(self):
        def collect(i):
            self.clock.wait(61)
            return f.RehearsalRecord("FIXTURE-PASS", 0)
        self.assertEqual("collection-time-budget", f.rehearse_fixture_schedule(collect, self.clock, self.clock.wait)["reason"])
    def test_wait_too_short(self):
        r = f.rehearse_fixture_schedule(self.collect, self.clock, lambda n:self.clock.wait(n-1))
        self.assertEqual("invalid-schedule-clock-or-spacing", r["reason"])
        self.assertEqual(1, len(self.calls))
    def test_exception_stops(self):
        def collect(i):
            raise RuntimeError("private fixture detail")
        r = f.rehearse_fixture_schedule(collect, self.clock, self.clock.wait)
        self.assertEqual("fixture-callback-error", r["reason"])
        self.assertNotIn("private fixture", str(r))
