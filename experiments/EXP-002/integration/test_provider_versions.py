"""Offline version metadata and continuity checks; no provider commands."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import provider_versions as v
import private_provenance as p
import run_capture_c22b as c
import windows_provider_runner as w
import test_c22b_capture as t
from discovery import stamp


class VersionTests(unittest.TestCase):
    def test_nvidia_cli_separate_from_driver(self):
        sample="NVIDIA-SMI version  : 620.73.04\nNVML version : 13.620.73.04\nDRIVER version : 621.40\nCUDA Version : 13.0\n"
        self.assertEqual("620.73.04",v.parse_nvidia_version(sample))
        self.assertEqual({"nvidia_cli_version":"620.73.04"},w.validate_output("nvidia-version",sample.encode()))
    def test_driver_only_not_version(self):
        with self.assertRaises(ValueError): v.parse_nvidia_version("DRIVER version : 621.40")
    def test_duplicate_version(self):
        with self.assertRaises(ValueError):
            v.parse_nvidia_version("NVIDIA-SMI version : 620.73.04\nNVIDIA-SMI version : 621.40")
    def test_malformed_nvidia(self):
        with self.assertRaises(ValueError): v.parse_nvidia_version("NVIDIA-SMI version : anything")
    def test_lscpu(self):
        self.assertEqual("2.39.3",v.parse_lscpu_version("lscpu from util-linux 2.39.3\n"))
    def test_lscpu_bad(self):
        with self.assertRaises(ValueError): v.parse_lscpu_version("unexpected 2.39.3")
    def test_fingerprint_change(self):
        with TemporaryDirectory() as tmp:
            f=Path(tmp)/"tool";f.write_bytes(b"fixture")
            fingerprint=v.fingerprint(f);v.require_same(fingerprint,f)
            f.write_bytes(b"changed fixture")
            with self.assertRaisesRegex(ValueError,"executable-changed"):v.require_same(fingerprint,f)


class VersionBundleTests(unittest.TestCase):
    def setUp(self):
        fixture=t.SnapshotTests();fixture.setUp()
        self.result,self.guest=fixture.result,fixture.guest
        stamp_start=stamp(self.guest[2]);stamp_end=stamp(self.guest[3])
        entry=lambda value:{"value":value,"started":stamp_start,"finished":stamp_end,"continuity":"file-stat-checked"}
        report=dict(self.result["provider_reports"][1],provider="nvidia-version")
        self.result["provider_reports"].insert(2,report)
        self.result["host_nvidia_cli_version"]=entry("621.40")
        self.guest[0]["cpu"]=replace(self.guest[0]["cpu"],version="util-linux-lscpu-2.39.3")
        self.guest=(self.guest[0],replace(self.guest[1],version="nvidia-smi-620.73.04"),*self.guest[2:])
        self.versions={"guest_lscpu":entry("2.39.3"),"guest_nvidia_smi":entry("620.73.04")}
        self.snapshot,_=c.assemble_snapshot(self.result,self.guest,"C:",inventory_versions=True)
        self.bundle=p.build_bundle(self.result,self.guest,self.snapshot,"fixture-nvml",self.versions)
    def test_version_binding_replay(self):
        self.assertEqual("PASS",p.verify_bundle(self.bundle,self.snapshot)["source_extract_replay"])
        inventory=self.bundle["version_inventory"]
        self.assertEqual(["windows-cim-provider","provider-executable-hashes"],inventory["exact_provider_versions_or_hashes_pending"])
        self.assertEqual("621.40",inventory["selected_cli_versions"]["host_nvidia_smi"]["value"])
    def test_missing_host_version(self):
        self.result["host_nvidia_cli_version"]=None
        with self.assertRaisesRegex(c.GuardStop,"version-unresolved"):
            c.assemble_snapshot(self.result,self.guest,"C:",inventory_versions=True)
    def test_unrequested_version_sequence_fails(self):
        with self.assertRaisesRegex(c.GuardStop,"host-provider-evidence-incomplete"):
            c.assemble_snapshot(self.result,self.guest,"C:")
    def test_mismatched_version(self):
        self.bundle["version_inventory"]["selected_cli_versions"]["guest_nvidia_smi"]["value"]="123.45"
        with self.assertRaisesRegex(ValueError,"binding-mismatch"):p.verify_bundle(self.bundle,self.snapshot)
    def test_missing_inventory(self):
        self.bundle["version_inventory"]["selected_cli_versions"]={}
        with self.assertRaisesRegex(ValueError,"inventory-missing"):p.verify_bundle(self.bundle,self.snapshot)
    def test_version_window(self):
        self.bundle["version_inventory"]["selected_cli_versions"]["host_nvidia_smi"]["finished"]="2099-01-01T00:00:00Z"
        with self.assertRaisesRegex(ValueError,"inventory-window"):p.verify_bundle(self.bundle,self.snapshot)
