"""CORE-006 offline adapter tests; no real machine reads."""
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from albert.contracts import Actor, Goal, Outcome
from albert.memory import MEMORY, MemoryActor, MemoryReadPolicy, RAM_METRICS, VRAM_METRICS
from albert.runtime import ActorRuntime, TaskRequest
from albert.system_memory import (
    RAM_SUBJECT, WindowsMemoryProvider, NvidiaMemoryProvider, canonical_uuid,
    discover_nvidia, select_gpu, parse_nvidia_memory, nvidia_query,
)
from run_real_memory import ScriptedIntent, validate

NOW = datetime(2026, 12, 31, tzinfo=timezone.utc)
GPU = "GPU-12345678-abcd-1234-5678-123456789abc"
OTHER = "GPU-87654321-abcd-1234-5678-123456789abc"
RAM_TOTAL = "memory.visible_total_bytes"
RAM_FREE = "memory.available_bytes"
GPU_TOTAL = "accelerator.dedicated_memory_total_bytes"
GPU_FREE = "accelerator.dedicated_memory_free_bytes"


class ProviderTests(unittest.TestCase):
    def test_windows_values_provenance_and_freshness(self):
        provider = WindowsMemoryProvider(lambda: (32 * 2**30, 12 * 2**30), lambda: NOW)
        for metric, expected in ((RAM_TOTAL, 32 * 2**30), (RAM_FREE, 12 * 2**30)):
            obs = provider(RAM_SUBJECT, metric)
            self.assertEqual(obs.value_bytes, expected)
            self.assertEqual(obs.source, "GlobalMemoryStatusEx")
            self.assertTrue(obs.fresh_at(NOW))
            self.assertFalse(obs.fresh_at(NOW + timedelta(seconds=5)))

    def test_invalid_ram_pair(self):
        for values in ((0, 0), (1, 2), (2, -1), (True, 0), (2.0, 1)):
            with self.subTest(values=values), self.assertRaises(ValueError):
                WindowsMemoryProvider(lambda: values)(RAM_SUBJECT, RAM_TOTAL)

    def test_windows_scope_rejects_before_reader_call(self):
        def fail():
            self.fail("unexpected read")
        provider = WindowsMemoryProvider(fail)
        for subject, metric in (("wrong", RAM_TOTAL), (RAM_SUBJECT, GPU_FREE)):
            with self.assertRaises(ValueError):
                provider(subject, metric)

    def test_nvidia_metric_conversion_and_exact_query(self):
        calls = []
        def query(args):
            calls.append(args)
            return f"{GPU}, 8192, 2560\n"
        provider = NvidiaMemoryProvider(GPU, query, lambda: NOW)
        self.assertEqual(provider(provider.subject, GPU_TOTAL).value_bytes, 8 * 2**30)
        observation = provider(provider.subject, GPU_FREE)
        self.assertEqual(observation.value_bytes, 2560 * 2**20)
        self.assertEqual(observation.source, "nvidia-smi:memory")
        self.assertEqual(observation.valid_until, NOW + timedelta(seconds=15))
        self.assertEqual(calls[0], ("-i", GPU, "--query-gpu=uuid,memory.total,memory.free",
                                    "--format=csv,noheader,nounits"))

    def test_nvidia_rejects_unavailable_invalid_or_wrong_device(self):
        for raw in ("", f"{OTHER}, 8192, 2560", f"{GPU}, N/A, 0",
                    f"{GPU}, 0, 0", f"{GPU}, 1, 2", f"{GPU}, 1, -1",
                    f"{GPU}, 10.2, 1", f"{GPU}, 20, 1\n{OTHER},20,1",
                    f"{GPU}, 20, 1, extra"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_nvidia_memory(raw, GPU)

    def test_nvidia_scope_rejects_before_query(self):
        def fail(args):
            self.fail("unexpected query")
        provider = NvidiaMemoryProvider(GPU, fail)
        for subject, metric in (("wrong", GPU_TOTAL), (provider.subject, RAM_FREE)):
            with self.assertRaises(ValueError):
                provider(subject, metric)

    def test_discovery_only_queries_identity(self):
        calls = []
        def query(args):
            calls.append(args)
            return GPU.upper() + "\n"
        self.assertEqual(discover_nvidia(query), (GPU,))
        self.assertEqual(calls, [("--query-gpu=uuid", "--format=csv,noheader,nounits")])

    def test_discovery_rejects_duplicates_and_malformed(self):
        for raw in (f"{GPU}\n{GPU}", "0", "GPU-unknown"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                discover_nvidia(lambda args: raw)

    def test_selection_requires_unique_or_explicit_identity(self):
        self.assertEqual(select_gpu((GPU,)), GPU)
        self.assertIsNone(select_gpu(()))
        self.assertIsNone(select_gpu((GPU, OTHER)))
        self.assertEqual(select_gpu((GPU, OTHER), OTHER), OTHER)
        with self.assertRaises(ValueError):
            select_gpu((GPU,), OTHER)
        with self.assertRaises(ValueError):
            canonical_uuid("0")

    def test_cli_timeout_and_no_shell(self):
        with patch("albert.system_memory.subprocess.run") as run:
            run.return_value.stdout = GPU + "\n"
            self.assertEqual(nvidia_query(("--query-gpu=uuid",)), GPU + "\n")
            run.assert_called_once_with(["nvidia-smi", "--query-gpu=uuid"],
                                       timeout=12, check=True, capture_output=True,
                                       text=True, encoding="ascii")

    def test_cli_failure_is_not_zero(self):
        with patch("albert.system_memory.subprocess.run", side_effect=subprocess.TimeoutExpired(
                "nvidia-smi", 12)), self.assertRaises(subprocess.TimeoutExpired):
            nvidia_query(("--query-gpu=uuid",))

    def test_policy_denial_prevents_native_read(self):
        calls = []
        provider = WindowsMemoryProvider(lambda: (calls.append(True) or (10, 5)))
        scope = {RAM_SUBJECT: RAM_METRICS}
        runtime = ActorRuntime([Actor("human")], [MemoryActor("ram", scope, provider)],
                               MemoryReadPolicy(frozenset(), scope))
        goal = Goal("goal", "human", "read memory")
        request = TaskRequest("task", "goal", 1, "human", MEMORY.ref,
                              (("subject", RAM_SUBJECT), ("metric", RAM_TOTAL)))
        self.assertEqual(runtime.submit("human", goal, request).outcome, Outcome.DENIED)
        self.assertEqual(calls, [])


class RunnerTests(unittest.TestCase):
    def test_full_fixture_runner_journal(self):
        ram = WindowsMemoryProvider(lambda: (32 * 2**30, 12 * 2**30))
        gpu = NvidiaMemoryProvider(GPU, lambda args: f"{GPU},8192,2560")
        with tempfile.TemporaryDirectory() as temp, redirect_stdout(io.StringIO()):
            output = Path(temp) / "test-run"
            self.assertTrue(validate(output, ram, gpu, ScriptedIntent(), "selected", "fixture"))
            with zipfile.ZipFile(output.with_suffix(".zip")) as archive:
                summary = json.loads(archive.read("summary.json"))
                journal = json.loads(archive.read("conversation.json"))
            self.assertEqual(summary["outcome"], "PASS")
            self.assertEqual(summary["measurement_mode"], "fixture")
            self.assertTrue(summary["refinement_correlation"])
            self.assertEqual(len(journal["turns"]), 5)
            self.assertEqual(journal["turns"][1]["response"], "VRAM dedicada disponible: 2.50 GiB.")
            self.assertIsNone(journal["turns"][-1]["dispatch"])

    def test_missing_gpu_keeps_ram_and_records_deviation(self):
        ram = WindowsMemoryProvider(lambda: (32 * 2**30, 12 * 2**30))
        with tempfile.TemporaryDirectory() as temp, redirect_stdout(io.StringIO()):
            output = Path(temp) / "test-run"
            self.assertFalse(validate(output, ram, None, ScriptedIntent(), "ambiguous", "fixture"))
            summary = json.loads((output / "summary.json").read_text())
            self.assertEqual(summary["outcome"], "DEVIATION")
            self.assertEqual([c["passed"] for c in summary["checks"]],
                             [True, False, True, False, True])

    def test_failed_nvidia_does_not_invalidate_ram(self):
        ram = WindowsMemoryProvider(lambda: (32 * 2**30, 12 * 2**30))
        gpu = NvidiaMemoryProvider(GPU, lambda args: "N/A")
        with tempfile.TemporaryDirectory() as temp, redirect_stdout(io.StringIO()):
            output = Path(temp) / "test-run"
            self.assertFalse(validate(output, ram, gpu, ScriptedIntent(), "selected", "fixture"))
            summary = json.loads((output / "summary.json").read_text())
            self.assertEqual([c["passed"] for c in summary["checks"]],
                             [True, False, True, False, True])


if __name__ == "__main__":
    unittest.main(verbosity=2)
