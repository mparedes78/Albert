"""Contract resolution, contextual correction, and preserved authorization."""
import unittest
from unittest.mock import Mock, patch

from albert import Intent
import conversation_core as core
from intent_contracts import CONTRACTS
import benchmark_dialogue_models as benchmark
from test_conversation_r2 import response


class ContractResolutionTests(unittest.TestCase):
    def test_registry(self):
        self.assertEqual(set(CONTRACTS),set(core.SUPPORTED))
        self.assertEqual(CONTRACTS[Intent.MEDIA_SEARCH].missing({}),("query",))
        self.assertEqual(CONTRACTS[Intent.MEDIA_SEARCH].missing({"query":"Queen"}),())
        self.assertEqual(CONTRACTS[Intent.HARDWARE].missing({}),())

    @patch("conversation_core.request_local")
    def test_direct_media(self,request):
        request.return_value=response({"intent":"media.search","query":"Queen"})
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Quiero escuchar Queen en YouTube.").kind,"CONFIRM")
        self.assertEqual(session.pending,core.Plan(Intent.MEDIA_SEARCH,"Queen"))
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_malformed_generic_then_slot_and_correction(self,request):
        request.return_value=response({"intent":"media.search","query":None})
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Quiero escuchar música.").kind,"CLARIFY")
        self.assertEqual(session.incomplete_intent,Intent.MEDIA_SEARCH)
        self.assertEqual(session.handle("Ramones.").kind,"CONFIRM")
        self.assertEqual(session.pending.query,"Ramones")
        self.assertEqual(session.handle("Mejor Queen.").kind,"CONFIRM")
        self.assertEqual(session.pending.query,"Queen")
        request.assert_called_once()
        self.assertEqual(session.handle("Cancelá todo.").kind,"CANCELLED")
        self.assertIsNone(session.pending)
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_direct_dollar_and_hardware_descriptors(self,request):
        for phrase,intent,query in [
            ("Quiero la cotización del dólar.",Intent.EXCHANGE_RATE,"dólar"),
            ("Albert decime cuánta memoria y capacidad de GPU tenemos disponible",Intent.HARDWARE,"memoria y capacidad de GPU")]:
            request.return_value=response({"intent":intent.value,"query":query})
            session=core.Conversation(executor=Mock())
            self.assertEqual(session.handle(phrase).kind,"CONFIRM")
            self.assertEqual(session.pending,core.Plan(intent))
            session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_descriptor_reject_invented_or_unsafe(self,request):
        for phrase,query in [("Dame la cotización del dólar","blue"),
                             ("Dame la cotización del dólar","https://dolar"),
                             ("No quiero la cotización del dólar","dólar"),
                             ("Dame RAM y cotización del dólar","dólar")]:
            request.return_value=response({"intent":"research.exchange-rate","query":query})
            with self.assertRaises(core.DialogueModelError):
                core.infer_action((phrase,))

    @patch("conversation_core.request_local")
    def test_topic_switch_revokes_previous(self,request):
        request.side_effect=[response({"intent":"research.exchange-rate","query":"dólar"}),
                             response({"intent":"media.search","query":"Ramones"})]
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Quiero la cotización del dólar.").kind,"CONFIRM")
        self.assertEqual(session.handle("Quiero escuchar Ramones en YouTube.").kind,"CONFIRM")
        self.assertEqual(session.chain,["Quiero escuchar Ramones en YouTube."])
        self.assertEqual(session.pending.query,"Ramones")
        self.assertEqual(len(session.history),4)
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_negated_switch_not_authorized(self,request):
        request.side_effect=[response({"intent":"unrecognized","query":""}),
                             response({"intent":"research.exchange-rate","query":""}),
                             response("¿Qué querés consultar?")]
        session=core.Conversation(executor=Mock())
        session.handle("Quiero escuchar música.")
        session.handle("No quiero la cotización del dólar.")
        self.assertIsNone(session.pending)
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_explicit_replacement(self,request):
        request.side_effect=[response({"intent":"unrecognized","query":""}),
                             response({"intent":"research.exchange-rate","query":"dólar"})]
        session=core.Conversation(executor=Mock())
        session.handle("Quiero escuchar música.")
        self.assertEqual(session.handle("No, mejor dame la cotización del dólar.").kind,"CONFIRM")
        self.assertEqual(session.pending,core.Plan(Intent.EXCHANGE_RATE))
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_transport_failure_not_hidden(self,request):
        request.side_effect=OSError("offline")
        self.assertEqual(core.Conversation().handle("Quiero escuchar música.").kind,"UNAVAILABLE")

    def test_equivalence_is_evaluation_only(self):
        actual={"intent":"media.search","query":"princesitas del panal"}
        self.assertFalse(benchmark.records_match(actual,"media.search","las princesitas del panal"))
        self.assertTrue(benchmark.equivalent_match(actual,"media.search","las princesitas del panal","princesitas"))
        self.assertFalse(benchmark.equivalent_match(actual,"media.search","las princesitas del panal","other"))

    def test_slot_not_unrelated_imperative(self):
        for text in ("Cerrá la ventana.", "Decime la hora.", "Abrí Facebook."):
            self.assertIsNone(core.media_choice(("Quiero escuchar música.",text)))
