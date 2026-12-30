"""Generic resolver and v2 conversation integration regressions."""
import json
import unittest
from unittest.mock import Mock,patch

from albert import Intent
import conversation_core as core
from intent_contracts import IntentContract,ParameterSpec,IntentResolver,RESOLVER
import benchmark_dialogue_models as benchmark
from test_conversation_r2 import response


class GenericContractTests(unittest.TestCase):
    def setUp(self):
        # Synthetic planning fixture: no real file, tool, agent or side effect.
        self.resolver=IntentResolver({
            "fixture.ping":IntentContract("fixture"),
            "fixture.schedule":IntentContract("fixture",(
                ParameterSpec("label",question="Label?",parse_answer=str.strip),
                ParameterSpec("count",int,question="Count?",validator=lambda x:1<=x<=5,parse_answer=int),
                ParameterSpec("enabled",bool,required=False,default=True),
                ParameterSpec("note",required=False),
            )),
        })

    def test_parameterless_contract(self):
        state=self.resolver.resolve("fixture.ping",{})
        self.assertTrue(state.complete)
        self.assertEqual(state.parameters,{})
        with self.assertRaises(ValueError):
            self.resolver.resolve("fixture.ping",{"query":""})

    def test_multislot_success_and_default(self):
        state=self.resolver.resolve("fixture.schedule",{})
        self.assertEqual(state.missing,("label","count"))
        self.assertEqual(state.question,"Label?")
        self.assertEqual(state.parameters,{"enabled":True})
        second=self.resolver.fill_next(state,"Project")
        self.assertEqual(second.missing,("count",))
        self.assertEqual(second.question,"Count?")
        self.assertEqual(state.missing,("label","count"))
        complete=self.resolver.fill_next(second,"3")
        self.assertTrue(complete.complete)
        self.assertEqual(complete.parameters,{"label":"Project","count":3,"enabled":True})
        with self.assertRaises(ValueError):
            self.resolver.fill_next(complete,"extra")

    def test_complete_multislot_explicit_optional(self):
        state=self.resolver.resolve("fixture.schedule",{"label":"Project","count":1,"enabled":False,"note":"Test"})
        self.assertTrue(state.complete)
        self.assertFalse(state.parameters["enabled"])
        self.assertEqual(state.parameters["note"],"Test")

    def test_reject_bad_values(self):
        for value in ("3",True,0,6,None,3.5,[]):
            with self.subTest(value=value),self.assertRaises(ValueError):
                self.resolver.resolve("fixture.schedule",{"count":value})
        with self.assertRaises(ValueError):
            self.resolver.resolve("fixture.schedule",{"label":" "})
        with self.assertRaises(ValueError):
            self.resolver.resolve("fixture.schedule",{"not_declared":1})
        with self.assertRaises(ValueError):
            self.resolver.resolve("fixture.schedule",None)

    def test_failures_do_not_mutate_state(self):
        state=self.resolver.resolve("fixture.schedule",{"label":"Project"})
        with self.assertRaises(ValueError):
            self.resolver.fill_next(state,"99")
        copy=state.parameters
        copy["label"]="Changed"
        self.assertEqual(state.parameters["label"],"Project")
        self.assertEqual(state.missing,("count",))

    def test_registry_validation(self):
        for fields in (
            (ParameterSpec("x"),),
            (ParameterSpec("x",required=False,default=None),),
            (ParameterSpec("x",required=False),ParameterSpec("x",required=False)),
        ):
            with self.assertRaises(ValueError):
                IntentContract("fixture",fields)

    def test_registry_extension_without_resolver_changes(self):
        registry={"fixture.new":IntentContract("fixture",(
            ParameterSpec("first",question="First?",parse_answer=str.strip),
            ParameterSpec("second",question="Second?",parse_answer=str.strip)))}
        resolver=IntentResolver(registry)
        state=resolver.resolve("fixture.new",{})
        for answer in ("A","B"):
            state=resolver.fill_next(state,answer)
        self.assertEqual(state.parameters,{"first":"A","second":"B"})
        self.assertTrue(state.complete)
        self.assertNotIn("fixture.new",core.ACTION_PROMPT)
        with self.assertRaises(ValueError):
            RESOLVER.resolve("fixture.new",{})


class V2IntegrationTests(unittest.TestCase):
    @patch("conversation_core.request_local")
    def test_parameterless_v2(self,request):
        request.return_value=response({"intent":"media.open-youtube","parameters":{}})
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Albert, abrí YouTube").kind,"CONFIRM")
        self.assertEqual(session.pending,core.Plan(Intent.MEDIA_OPEN_YOUTUBE))
        body=json.loads(request.call_args.args[0])
        self.assertIn("parameters",body["messages"][0]["content"])
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_v2_missing_slot_and_correction(self,request):
        request.return_value=response({"intent":"media.search","parameters":{}})
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Quiero escuchar música.").kind,"CLARIFY")
        self.assertEqual(session.resolution.missing,("query",))
        self.assertEqual(session.handle("Ramones.").kind,"CONFIRM")
        self.assertEqual(session.handle("Mejor Queen.").kind,"CONFIRM")
        self.assertEqual(session.pending.query,"Queen")
        request.assert_called_once()
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_v2_complete_search(self,request):
        request.return_value=response({"intent":"media.search","parameters":{"query":"Queen"}})
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Quiero escuchar Queen en YouTube.").kind,"CONFIRM")
        self.assertEqual(session.pending.query,"Queen")
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_v2_invalid_extra_fields(self,request):
        for record in (
            {"intent":"media.open-youtube","parameters":{"query":""}},
            {"intent":"media.open-youtube","parameters":None},
            {"intent":"media.open-youtube","parameters":{},"query":""},
            {"intent":"hardware.status","parameters":{"unexpected":True}},
            {"intent":"fixture.new","parameters":{}},
        ):
            request.return_value=response(record)
            with self.assertRaises(core.DialogueModelError):
                core.infer_action(("Albert, abrí YouTube",))

    @patch("conversation_core.request_local")
    def test_null_legacy_is_normalized_for_all_parameterless_contracts(self,request):
        for intent,text in [
            (Intent.MEDIA_OPEN_YOUTUBE,"Albert, abrí YouTube"),
            (Intent.HARDWARE,"Decime cuánta RAM tenemos disponible"),
            (Intent.EXCHANGE_RATE,"Dame la cotización del dólar"),
            (Intent.PUBLIC_MUSIC,"Poneme música cualquiera")]:
            request.return_value=response({"intent":intent.value,"query":None})
            self.assertEqual(core.infer_action((text,))["query"],"")

    @patch("conversation_core.request_local")
    def test_v2_no_untrusted_authorization(self,request):
        request.return_value=response({"intent":"media.search","parameters":{"query":"Beatles"}})
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Quiero escuchar Queen en YouTube").kind,"CLARIFY")
        session.executor.assert_not_called()
        self.assertIsNone(session.pending)

    def test_v2_benchmark_scores_and_preserves_raw(self):
        case=benchmark.CLASSIFIER_CASES[6]
        record={"intent":"media.search","parameters":{}}
        with patch("conversation_core.request_local",return_value=response(record)):
            with benchmark.use_model(benchmark.MODELS[0]) as recorder:
                row=benchmark.evaluate_classifier(case,recorder,1)
        self.assertTrue(row["match"])
        self.assertTrue(row["raw_v2_expected_match"])
        self.assertFalse(row["raw_match"])
        self.assertEqual(row["raw"],record)
        self.assertEqual(benchmark.comparison_record({"intent":"media.open-youtube","parameters":{}}),
                         {"intent":"media.open-youtube","query":""})
