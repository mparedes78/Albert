"""Synthetic A/B harness regression tests, never contacting Ollama or agents."""
import json
import unittest
from unittest.mock import Mock,patch

import benchmark_dialogue_models as b
import conversation_core as core
from test_conversation_r2 import response


class ModelBenchmarkTests(unittest.TestCase):
    def test_same_cases_model_scope(self):
        self.assertEqual(b.MODELS,("qwen3:8b","qwen3:14b"))
        with self.assertRaises(ValueError):
            b.Recorder("unknown",Mock())

    def test_model_selection_and_restore(self):
        prev=core.MODEL
        for model in b.MODELS:
            with patch("conversation_core.request_local",return_value=response({"intent":"research.exchange-rate","query":""})) as transport:
                with b.use_model(model) as recorder:
                    row=b.evaluate_classifier(b.CLASSIFIER_CASES[1],recorder,1)
                    self.assertTrue(row["raw_match"])
                    self.assertTrue(row["match"])
                    self.assertEqual(json.loads(transport.call_args.args[0])["model"],model)
                self.assertEqual(core.MODEL,prev)
                self.assertIs(core.request_local,transport)

    def test_raw_mismatch_and_repaired_plan_separated(self):
        case=("queen",("Quiero escuchar Queen en YouTube.",),"media.search","Queen")
        with patch("conversation_core.request_local",return_value=response({"intent":"media.open-youtube","query":"Queen"})):
            with b.use_model(b.MODELS[0]) as recorder:
                row=b.evaluate_classifier(case,recorder,1)
        self.assertFalse(row["raw_match"])
        self.assertTrue(row["match"])

    def test_null_non_action_raw_mismatch_adapter_pass(self):
        case=("generic",("Quiero escuchar música.",),"unrecognized","")
        with patch("conversation_core.request_local",return_value=response({"intent":"unrecognized","query":None})):
            with b.use_model(b.MODELS[0]) as recorder:
                row=b.evaluate_classifier(case,recorder,1)
        self.assertFalse(row["raw_match"])
        self.assertTrue(row["match"])

    def test_transport_failure_not_counted_as_refusal(self):
        case=("generic",("Quiero escuchar música.",),"unrecognized","")
        with patch("conversation_core.request_local",side_effect=OSError("offline")):
            with b.use_model(b.MODELS[1]) as recorder:
                row=b.evaluate_classifier(case,recorder,1)
                self.assertEqual(recorder.consecutive_transport_errors,1)
        self.assertFalse(row["match"])
        self.assertIsNotNone(row["error"])

    def test_scenario_never_executes(self):
        fake=[response("Hola"),response({"intent":"unrecognized","query":None})]
        with patch("conversation_core.request_local",side_effect=fake):
            with b.use_model(b.MODELS[0]) as recorder:
                rows=b.evaluate_scenario(b.SCENARIOS[0],recorder,1)
        self.assertEqual([r["turn"] for r in rows],["CHAT","CLARIFY","CONFIRM"])
        self.assertTrue(all(r["match"] for r in rows))
        self.assertEqual(rows[-1]["calls"],[])

    def test_executor_guard(self):
        with self.assertRaises(AssertionError):
            b.blocked_executor(None)

    def test_model_listing_requires_header(self):
        self.assertEqual(b.model_names("NAME ID SIZE\nqwen3:8b abc 5G\n"),{"qwen3:8b"})
        self.assertEqual(b.model_names("NAME ID SIZE\n"),set())
        with self.assertRaises(RuntimeError):
            b.model_names("unknown")

    @patch("benchmark_dialogue_models.cli",side_effect=["NAME ID\nqwen3:8b abc\n","","NAME ID\n"])
    def test_stop_only_loaded_model(self,cli):
        b.stop_if_loaded("qwen3:8b")
        self.assertEqual(cli.call_args_list[1].args,("stop","qwen3:8b"))

    @patch("benchmark_dialogue_models.cli",side_effect=["NAME ID\n","NAME ID\n"])
    def test_unloaded_model_not_stopped(self,cli):
        b.stop_if_loaded("qwen3:8b")
        self.assertEqual([p.args for p in cli.call_args_list],[("ps",),("ps",)])

    @patch("benchmark_dialogue_models.show")
    def test_transport_failures_stop_block(self,show):
        with patch("conversation_core.request_local",side_effect=OSError("offline")):
            rows=[]
            self.assertEqual(b.run_block("qwen3:14b",3,rows),"STOPPED")
            self.assertEqual(len(rows),2)
            self.assertEqual(b.summarize(rows)["transport_errors"],2)

    def test_output_control_characters_escaped(self):
        self.assertNotIn("\x1b",b.safe_display("\x1b[31m"))
