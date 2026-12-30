"""Registry-derived generation constraints and independent local enforcement."""
import json
import unittest
from unittest.mock import Mock,patch

from albert import Intent
import conversation_core as core
from intent_contracts import IntentContract,ParameterSpec,IntentResolver,RESOLVER,CONTRACTS
import benchmark_dialogue_models as benchmark
from test_conversation_r2 import response


class SchemaTests(unittest.TestCase):
    def branches(self,resolver=RESOLVER):
        return {branch["properties"]["intent"]["enum"][0]:branch
                for branch in resolver.output_schema()["anyOf"]}

    def test_registry_complete_coverage(self):
        branches=self.branches()
        self.assertEqual(set(branches),{intent.value for intent in CONTRACTS}|{"unrecognized"})
        for branch in branches.values():
            self.assertEqual(set(branch["required"]),{"intent","parameters"})
            self.assertFalse(branch["additionalProperties"])
            self.assertFalse(branch["properties"]["parameters"]["additionalProperties"])

    def test_direct_intents_have_empty_object(self):
        branches=self.branches()
        for intent,contract in CONTRACTS.items():
            if not contract.parameters:
                self.assertEqual(branches[intent.value]["properties"]["parameters"]["properties"],{})
                self.assertTrue(RESOLVER.valid_v2_record({"intent":intent.value,"parameters":{}}))
                self.assertFalse(RESOLVER.valid_v2_record({"intent":intent.value,"parameters":{"query":""}}))

    def test_partial_and_complete_records(self):
        params=self.branches()[Intent.MEDIA_SEARCH.value]["properties"]["parameters"]
        self.assertNotIn("required",params)
        self.assertEqual(params["properties"]["query"],{"type":"string","minLength":1,"maxLength":100})
        for fields in ({},{"query":"Queen"}):
            self.assertTrue(RESOLVER.valid_v2_record({"intent":"media.search","parameters":fields}))
        self.assertFalse(RESOLVER.resolve("media.search",{}).complete)

    def test_synthetic_extension_schema(self):
        resolver=IntentResolver({"fixture.schedule":IntentContract("test",(
            ParameterSpec("label",question="Label?",max_length=20),
            ParameterSpec("count",int,question="Count?"),
            ParameterSpec("enabled",bool,required=False,default=True)))})
        actual=self.branches(resolver)["fixture.schedule"]["properties"]["parameters"]
        self.assertEqual(actual["properties"]["label"]["maxLength"],20)
        self.assertEqual(actual["properties"]["count"],{"type":"integer"})
        self.assertEqual(actual["properties"]["enabled"],{"type":"boolean"})
        self.assertNotIn("required",actual)
        self.assertTrue(resolver.valid_v2_record({"intent":"fixture.schedule","parameters":{"count":2}}))
        self.assertFalse(resolver.valid_v2_record({"intent":"fixture.schedule","parameters":{"count":True}}))

    def test_fresh_schema(self):
        value=RESOLVER.output_schema()
        value["anyOf"].clear()
        self.assertGreater(len(RESOLVER.output_schema()["anyOf"]),1)

    def test_invalid_v2_contracts(self):
        for record in (
            None,[],{"intent":"media.open-youtube","parameters":None},
            {"intent":"unrecognized","parameters":{"x":1}},
            {"intent":"media.search","parameters":{"query":None}},
            {"intent":"media.search","parameters":{"query":"x"*101}},
            {"intent":"media.search","parameters":{"query":"https://somewhere.example"}},
            {"intent":"shell","parameters":{}},
            {"intent":"media.open-youtube","parameters":{},"query":""},
            {"intent":"media.open-youtube","query":None}):
            with self.subTest(record=record):
                self.assertFalse(RESOLVER.valid_v2_record(record))


class StructuredIntegrationTests(unittest.TestCase):
    @patch("conversation_core.request_local")
    def test_schema_sent_with_same_model_settings(self,request):
        request.return_value=response({"intent":"media.open-youtube","parameters":{}})
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Albert, abrí YouTube").kind,"CONFIRM")
        body=json.loads(request.call_args.args[0])
        self.assertEqual(body["format"],RESOLVER.output_schema())
        self.assertEqual(body["options"]["num_ctx"],2048)
        self.assertEqual(body["options"]["num_predict"],128)
        self.assertIs(body["think"],False)
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_missing_parameter_does_not_force_generation(self,request):
        request.return_value=response({"intent":"media.search","parameters":{}})
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Quiero escuchar música.").kind,"CLARIFY")
        self.assertEqual(session.handle("Ramones.").kind,"CONFIRM")
        request.assert_called_once()
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_malformed_response_fails_closed(self,request):
        request.return_value=response('{"intent":"media.open-youtube","parameters:{}} nonsense":"#"}')
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Albert, abrí YouTube").kind,"UNAVAILABLE")
        self.assertIsNone(session.pending)
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_schema_transport_failure_no_downgrade(self,request):
        request.side_effect=ValueError("unsupported format")
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Albert, abrí YouTube").kind,"UNAVAILABLE")
        request.assert_called_once()
        self.assertEqual(json.loads(request.call_args.args[0])["format"],RESOLVER.output_schema())
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_valid_schema_does_not_authorize_fabricated_query(self,request):
        request.return_value=response({"intent":"media.search","parameters":{"query":"Beatles"}})
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Quiero escuchar Queen en YouTube").kind,"CLARIFY")
        session.executor.assert_not_called()
        self.assertIsNone(session.pending)

    @patch("conversation_core.request_local")
    def test_metrics_distinguish_legacy_and_valid_v2(self,request):
        case=benchmark.CLASSIFIER_CASES[3]
        rows=[]
        for record in ({"intent":"media.open-youtube","query":None},
                       {"intent":"media.open-youtube","parameters":{}}):
            request.return_value=response(record)
            with benchmark.use_model(benchmark.MODELS[0]) as recorder:
                rows.append(benchmark.evaluate_classifier(case,recorder,1))
        summary=benchmark.summarize(rows)
        self.assertEqual(summary["classifier_authorized_correct"],2)
        self.assertEqual(summary["classifier_v2_contract_valid"],1)
        self.assertEqual(summary["schema_calls"],2)
        self.assertEqual(summary["schema_contract_valid"],1)
        self.assertEqual(rows[0]["calls"][0]["schema_sha256"],rows[1]["calls"][0]["schema_sha256"])
