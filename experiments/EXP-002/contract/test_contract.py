"""Synthetic tests only. These do not execute EXP-002 hardware collection."""
import copy
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from validate_snapshot import ROOT, freshness, load_snapshot, validate

BASE = load_snapshot(ROOT / "fixtures/virtualized.synthetic.json")
ALT = load_snapshot(ROOT / "fixtures/alternate.synthetic.json")


class ContractTests(unittest.TestCase):
    def assert_valid(self, data):
        self.assertEqual([], validate(data))

    def assert_invalid(self, mutate):
        data = copy.deepcopy(BASE)
        mutate(data)
        self.assertTrue(validate(data), "invalid fixture accepted")

    def test_virtualized(self):
        self.assert_valid(BASE)

    def test_alternate_platform(self):
        self.assert_valid(ALT)

    def test_unknown_version(self):
        self.assert_invalid(lambda d: d.update(schema_version="9.0.0"))

    def test_unknown_core_field(self):
        self.assert_invalid(lambda d: d.update(typo=True))

    def test_non_namespaced_extension(self):
        self.assert_invalid(lambda d: d["extensions"].update(extra=True))

    def test_duplicate_entity(self):
        self.assert_invalid(lambda d: d["entities"].append(d["entities"][0]))

    def test_duplicate_provider(self):
        self.assert_invalid(lambda d: d["providers"].append(d["providers"][0]))

    def test_active_context_type(self):
        self.assert_invalid(lambda d: d.update(execution_context_id="host-001"))

    def test_missing_backing(self):
        self.assert_invalid(lambda d: d["entities"][1].update(backing_host_id="missing"))

    def test_wrong_backing_type(self):
        self.assert_invalid(lambda d: d["entities"][1].update(backing_host_id="device-001"))

    def test_cycle(self):
        self.assert_invalid(lambda d: d["entities"][0].update(parent_id="guest-001"))

    def test_unresolved_device(self):
        data = copy.deepcopy(BASE)
        view = data["entities"][3]
        del view["backing_device_id"]
        view["backing_status"] = "unresolved"
        self.assert_valid(data)

    def test_contradictory_backing(self):
        self.assert_invalid(lambda d: d["entities"][3].update(backing_status="unresolved"))

    def test_missing_provider(self):
        self.assert_invalid(lambda d: d["observations"][0].update(provider_id="missing"))

    def test_wrong_subject_scope(self):
        self.assert_invalid(lambda d: d["observations"][0].update(subject_id="guest-001"))

    def test_wrong_metric_scope(self):
        self.assert_invalid(lambda d: d["observations"][0].update(scope="execution_context"))

    def test_wrong_metric_category(self):
        self.assert_invalid(lambda d: d["observations"][0].update(category="constraint"))

    def test_wrong_unit(self):
        self.assert_invalid(lambda d: d["observations"][4].update(unit="MiB"))

    def test_negative_capacity(self):
        self.assert_invalid(lambda d: d["observations"][4].update(value=-1))

    def test_free_exceeds_total(self):
        self.assert_invalid(lambda d: d["observations"][4].update(value=8589934593))

    def test_nonfinite(self):
        self.assert_invalid(lambda d: d["extensions"].update({"fixture.bad": float("nan")}))

    def test_unknown_not_zero(self):
        self.assert_invalid(lambda d: d["observations"][11].update(value=0))

    def test_known_not_null(self):
        self.assert_invalid(lambda d: d["observations"][7].update(value=None))

    def test_reason_required(self):
        self.assert_invalid(lambda d: d["observations"][11].pop("reason_code"))

    def test_status_variants(self):
        for status in ("unknown", "unavailable", "unsupported", "error", "conflict"):
            with self.subTest(status=status):
                data = copy.deepcopy(BASE)
                data["observations"][7].update(value=None, status=status, reason_code="synthetic")
                self.assert_valid(data)

    def test_unlimited_quota(self):
        data = copy.deepcopy(BASE)
        data["observations"][5]["value"] = "unlimited"
        self.assert_valid(data)

    def test_invalid_quota(self):
        self.assert_invalid(lambda d: d["observations"][5].update(value={"numerator":1,"denominator":0}))

    def test_reversed_collection(self):
        self.assert_invalid(lambda d: d.update(collection_finished_at="2025-01-01T00:00:00Z"))

    def test_outside_provider_time(self):
        self.assert_invalid(lambda d: d["providers"][0].update(finished_at="2026-01-01T00:00:01Z"))

    def test_invalid_timestamp(self):
        self.assert_invalid(lambda d: d["observations"][4].update(observed_at="2026-99-01T00:00:00Z"))

    def test_invalid_ttl(self):
        self.assert_invalid(lambda d: d["observations"][4].update(valid_until="2026-01-01T00:00:33Z"))

    def test_freshness_boundary(self):
        value = BASE["observations"][4]
        self.assertEqual("fresh", freshness(value, datetime(2026,1,1,0,0,31,tzinfo=timezone.utc)))
        self.assertEqual("stale", freshness(value, datetime(2026,1,1,0,0,32,tzinfo=timezone.utc)))

    def test_duplicate_provider_metric(self):
        self.assert_invalid(lambda d: d["observations"].append(d["observations"][0]))

    def test_derived_requires_provenance(self):
        self.assert_invalid(lambda d: d["observations"][0].update(provenance="derived"))

    def test_duplicate_json_key(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "bad.json"
            p.write_text('{"a":1,"a":2}')
            with self.assertRaises(ValueError):
                load_snapshot(p)

    def test_nonfinite_json(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "bad.json"
            p.write_text('{"a":NaN}')
            with self.assertRaises(ValueError):
                load_snapshot(p)

    def test_size_limit(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "bad.json"
            p.write_bytes(b" " * 1048577)
            with self.assertRaises(ValueError):
                load_snapshot(p)


if __name__ == "__main__":
    unittest.main(verbosity=2)
