"""Generic multi-slot lifecycle and real dialogue adapter regressions."""
import unittest
from unittest.mock import Mock,patch

from intent_contracts import IntentContract,IntentResolver,ParameterSpec
from intent_lifecycle import IntentLifecycle
from albert import Intent,Result
import conversation_core as core
import lifecycle_benchmark as bench
from test_conversation_r2 import response


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.resolver=IntentResolver({"fixture.schedule":IntentContract("fixture",(
            ParameterSpec("label",question="Label?",parse_answer=str.strip),
            ParameterSpec("count",int,question="Count?",parse_answer=int,validator=lambda n:1<=n<=5),
            ParameterSpec("enabled",bool,required=False,default=True))),
            "fixture.ping":IntentContract("fixture")})
        self.flow=IntentLifecycle(self.resolver)
        self.auth=Mock(side_effect=lambda state,evidence:(state.intent,state.values))
        self.initial=self.resolver.resolve("fixture.schedule",{})

    def test_sequential_answers_and_correction(self):
        self.flow.stage(self.initial)
        self.assertEqual(self.flow.answer("Project").missing,("count",))
        self.assertEqual(self.flow.correct("label: Revised").parameters["label"],"Revised")
        state=self.flow.answer("3")
        self.assertEqual(state.parameters,{"enabled":True,"label":"Revised","count":3})
        plan=self.flow.propose(state,("Project","Revised","3"),10,self.auth)
        self.assertEqual(self.flow.consume(("Project","Revised","3"),5,self.auth),plan)
        self.assertIsNone(self.flow.consume(("Project","Revised","3"),5,self.auth))

    def test_incomplete_cannot_offer(self):
        self.assertIsNone(self.flow.propose(self.initial,("start",),10,self.auth))
        self.auth.assert_not_called()
        self.assertIsNone(self.flow.offer)

    def test_ambiguous_correction_revokes(self):
        state=self.resolver.resolve("fixture.schedule",{"label":"A","count":2})
        self.flow.propose(state,("A","2"),10,self.auth)
        with self.assertRaises(ValueError):
            self.flow.correct("B")
        self.assertIsNone(self.flow.offer)

    def test_invalid_named_slot_revokes(self):
        state=self.resolver.resolve("fixture.schedule",{"label":"A","count":2})
        self.flow.propose(state,("A","2"),10,self.auth)
        with self.assertRaises(ValueError):
            self.flow.correct("count: 99")
        self.assertIsNone(self.flow.consume(("A","2"),5,self.auth))

    def test_corrected_revision_requires_new_offer(self):
        state=self.resolver.resolve("fixture.schedule",{"label":"A","count":2})
        plan=self.flow.propose(state,("A","2"),10,self.auth)
        rev=self.flow.revision
        corrected=self.flow.correct("count: 3")
        self.assertGreater(self.flow.revision,rev)
        self.assertEqual(corrected.parameters["label"],"A")
        self.assertIsNone(self.flow.offer)
        new=self.flow.propose(corrected,("A","3"),10,self.auth)
        self.assertNotEqual(plan,new)
        self.assertEqual(self.flow.consume(("A","3"),9,self.auth),new)

    def test_changed_evidence_rejects(self):
        self.flow.propose(self.resolver.resolve("fixture.ping",{}),("ping",),10,self.auth)
        self.assertIsNone(self.flow.consume(("different",),5,self.auth))
        self.assertIsNone(self.flow.offer)

    def test_expired_rejects(self):
        self.flow.propose(self.resolver.resolve("fixture.ping",{}),("ping",),10,self.auth)
        self.assertIsNone(self.flow.consume(("ping",),10,self.auth))

    def test_policy_change_rejects(self):
        self.flow.propose(self.resolver.resolve("fixture.ping",{}),("ping",),10,self.auth)
        self.assertIsNone(self.flow.consume(("ping",),5,lambda state,evidence:None))

    def test_default_does_not_require_input(self):
        self.assertEqual(self.initial.missing,("label","count"))
        self.assertTrue(self.initial.parameters["enabled"])


class DialogueLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.executor=Mock(return_value=Result("FIXTURE","result"))
        self.session=core.Conversation(executor=self.executor)

    @patch("conversation_core.request_local")
    def test_literal_correction_then_exact_one_shot(self,request):
        request.return_value=response({"intent":"media.search","parameters":{"query":"Queen"}})
        self.assertEqual(self.session.handle("Quiero escuchar Queen en YouTube.").kind,"CONFIRM")
        self.assertEqual(self.session.handle("Mejor Ramones.").kind,"CONFIRM")
        self.assertEqual(self.session.handle("s").kind,"AGENT_RESULT")
        self.assertEqual(self.session.handle("s").kind,"NO_PENDING")
        request.assert_called_once()
        self.executor.assert_called_once_with(core.Plan(Intent.MEDIA_SEARCH,"Ramones"))

    @patch("conversation_core.request_local")
    def test_same_domain_switch_clears_old_evidence(self,request):
        request.side_effect=[response({"intent":"media.search","parameters":{"query":"Queen"}}),
                             response({"intent":"media.open-youtube","parameters":{}})]
        self.session.handle("Quiero escuchar Queen en YouTube.")
        self.assertEqual(self.session.handle("Albert, abrí YouTube").kind,"CONFIRM")
        self.assertEqual(self.session.chain,["Albert, abrí YouTube"])
        self.session.handle("s")
        self.executor.assert_called_once_with(core.Plan(Intent.MEDIA_OPEN_YOUTUBE))

    @patch("conversation_core.request_local")
    def test_bad_correction_no_stale_execution(self,request):
        request.return_value=response({"intent":"media.search","parameters":{"query":"Queen"}})
        self.session.handle("Quiero escuchar Queen en YouTube.")
        self.assertEqual(self.session.handle("Mejor no.").kind,"REJECTED")
        self.assertEqual(self.session.handle("s").kind,"NO_PENDING")
        request.assert_called_once()
        self.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_invalid_text_revokes(self,request):
        request.return_value=response({"intent":"hardware.status","parameters":{}})
        self.session.handle("Cuánta RAM tenemos")
        self.assertEqual(self.session.handle("x"*513).kind,"INVALID")
        self.assertEqual(self.session.handle("s").kind,"NO_PENDING")
        self.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_no_pending_does_not_call_model(self,request):
        self.assertEqual(self.session.handle("sí").kind,"NO_PENDING")
        request.assert_not_called()

    @patch("conversation_core.request_local")
    def test_failed_replacement_does_not_restore(self,request):
        request.side_effect=[response({"intent":"media.search","parameters":{"query":"Queen"}}),OSError("offline")]
        self.session.handle("Quiero escuchar Queen en YouTube.")
        self.assertEqual(self.session.handle("Albert, abrí YouTube").kind,"UNAVAILABLE")
        self.assertEqual(self.session.handle("s").kind,"NO_PENDING")
        self.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_target_harness_fake_executor(self,request):
        request.return_value=response({"intent":"hardware.status","parameters":{}})
        with bench.use_model(bench.MODEL) as recorder:
            rows=bench.evaluate(bench.CASES[0],recorder)
        self.assertTrue(all(row["match"] for row in rows))
        self.assertEqual(len(rows[-1]["synthetic_dispatches"]),1)

    @patch("conversation_core.request_local")
    def test_full_target_harness_with_fixtures(self,request):
        def model(body):
            import json
            text=json.loads(body)["messages"][-1]["content"]
            if "RAM" in text or "GPU" in text:
                record={"intent":"hardware.status","parameters":{}}
            elif "dólar" in text:
                record={"intent":"research.exchange-rate","parameters":{}}
            elif "abrí YouTube" in text:
                record={"intent":"media.open-youtube","parameters":{}}
            elif "Queen" in text:
                record={"intent":"media.search","parameters":{"query":"Queen"}}
            else:
                record={"intent":"media.search","parameters":{}}
            return response(record)
        request.side_effect=model
        with bench.use_model(bench.MODEL) as recorder:
            rows=[row for case in bench.CASES for row in bench.evaluate(case,recorder)]
        self.assertEqual(len(rows),24)
        self.assertTrue(all(row["match"] for row in rows))
