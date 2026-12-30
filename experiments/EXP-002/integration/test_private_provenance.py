"""Private evidence fixtures only. No real providers or private identifiers."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import test_c22b_capture as capture_tests
import test_adapters as a
import run_capture_c22b as capture
import private_provenance as p


class PrivateSourceTests(unittest.TestCase):
    def setUp(self):
        fixture = capture_tests.SnapshotTests()
        fixture.setUp()
        self.snapshot, _ = capture.assemble_snapshot(fixture.result, fixture.guest, 'C:')
        fixture.result["host_context"]["powershell_version"] = "5.1.0"
        self.bundle = p.build_bundle(fixture.result, fixture.guest, self.snapshot, "fixture")
    def test_replay_all_sources(self):
        review = p.verify_bundle(self.bundle, self.snapshot)
        self.assertEqual(14, review["reference_count"])
        self.assertEqual(len(self.snapshot["observations"]), review["observation_count"])
        self.assertEqual("PASS", review["source_extract_replay"])
        self.assertEqual("PENDING", review["exact_provider_versions"])
        self.assertNotIn(a.UUID1, json.dumps(review))
    def test_json_roundtrip(self):
        p.verify_bundle(json.loads(json.dumps(self.bundle)), self.snapshot)
    def test_missing_reference(self):
        del self.bundle["records"]["linux-memory-evidence"]
        with self.assertRaisesRegex(ValueError, "reference-coverage"):
            p.verify_bundle(self.bundle,self.snapshot)
    def test_timestamp_mismatch(self):
        self.bundle["records"]["linux-memory-evidence"]["finished_at"] = "2020-01-01T00:00:00Z"
        with self.assertRaisesRegex(ValueError, "provenance-mismatch"):
            p.verify_bundle(self.bundle,self.snapshot)
    def test_altered_source(self):
        self.bundle["records"]["linux-memory-evidence"]["extract"]["MemAvailable"]["$field"]["value"] -= 1
        with self.assertRaisesRegex(ValueError, "replay-mismatch"):
            p.verify_bundle(self.bundle,self.snapshot)
    def test_unexpected_source_field_rejected(self):
        self.bundle["records"]["windows-cpu-evidence"]["extract"]["rows"][0]["SerialNumber"] = "fixture-private"
        with self.assertRaisesRegex(ValueError, "unexpected-fields"):
            p.verify_bundle(self.bundle,self.snapshot)
    def test_observation_wrong_ref(self):
        self.snapshot["observations"][0]["evidence_ref"] = "linux-memory-evidence"
        with self.assertRaisesRegex(ValueError, "observation-reference"):
            p.verify_bundle(self.bundle,self.snapshot)
    def test_gpu_reconciliation_mismatch(self):
        self.bundle["post_host_gpu"]["extract"][0]["uuid"] = a.UUID2
        with self.assertRaisesRegex(ValueError, "identity-or-capacity-conflict"):
            p.verify_bundle(self.bundle,self.snapshot)
    def test_triplet_identity(self):
        bundles = [deepcopy(self.bundle) for _ in range(3)]
        for i,b in enumerate(bundles):
            b["snapshot_id"] = "fixture-"+str(i)
        self.assertEqual("CONSISTENT", p.compare_private_gpu_identity(bundles))
        for record in (bundles[1]["records"]["nvidia-host-evidence"],
                       bundles[1]["records"]["nvidia-guest-evidence"],bundles[1]["post_host_gpu"]):
            record["extract"][0]["uuid"] = a.UUID2
        self.assertEqual("CONFLICT",p.compare_private_gpu_identity(bundles))
        self.assertEqual("INCONCLUSIVE",p.compare_private_gpu_identity(bundles[:2]))
    def test_private_write_and_seal(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            p.write_private_bundle(root,self.bundle)
            self.assertEqual(0,(root/p.FILE_NAME).stat().st_mode & 0o077)
            p.c1.seal(root);p.c1.verify(root)
            with self.assertRaises(FileExistsError):
                p.write_private_bundle(root,self.bundle)
    def test_public_directory_rejected(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp);root.chmod(0o755)
            with self.assertRaisesRegex(ValueError,"directory-permissions"):
                p.write_private_bundle(root,self.bundle)
    def test_oversized_bundle(self):
        with TemporaryDirectory() as tmp:
            self.bundle["limitations"]=["x"*(2**20)]
            with self.assertRaisesRegex(p.c1.GuardStop,"evidence-file-cap"):
                p.write_private_bundle(Path(tmp),self.bundle)
