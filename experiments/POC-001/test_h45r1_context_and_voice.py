"""Owner-reported clarification, confirmation and speech formatting regressions."""
import json
import unittest
from unittest.mock import Mock,patch

from albert import Intent,Result
import conversation_core as core
from intent_contracts import RESOLVER
from active_conversation import addressed,review_input,run_active
from voice_conversation import spoken_message
from voice_format import clean_for_speech
from voice_evidence import VoiceEvidence
from test_voice_conversation import audio
from test_conversation_r2 import response
import research_agent as research
from test_research_agent import NOW,records


class ContextTests(unittest.TestCase):
    @patch("conversation_core.request_local")
    def test_direct_complete_after_music_draft(self,request):
        request.side_effect=[response({"intent":"media.search","parameters":{}}),
                             response({"intent":"unrecognized","parameters":{}})]
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Quiero escuchar música.").kind,"CLARIFY")
        turn=session.handle("Albert quiere la cotización del dólar.")
        self.assertEqual(turn.kind,"CONFIRM")
        self.assertEqual(session.chain,["Albert quiere la cotización del dólar."])
        self.assertEqual(session.pending,core.Plan(Intent.EXCHANGE_RATE))
        self.assertEqual(request.call_count,2)
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_complete_dollar_not_subject_to_market_question(self,request):
        request.return_value=response({"intent":"research.exchange-rate","parameters":{}})
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Quiero la cotización del dólar.").kind,"CONFIRM")
        self.assertIn("oficial, blue y MEP",core.plan_preview(session.pending))
        request.assert_called_once()

    @patch("conversation_core.request_local")
    def test_ambiguous_no_progress_resets_after_two_repeats(self,request):
        request.return_value=response({"intent":"unrecognized","parameters":{}})
        session=core.Conversation(executor=Mock())
        for _ in range(2):
            self.assertEqual(session.handle("Dólar").kind,"CLARIFY")
        self.assertEqual(session.handle("Dólar").kind,"RESET")
        self.assertEqual(session.chain,[])
        self.assertIsNone(session.pending)
        self.assertEqual(request.call_count,3)
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_missing_slot_repeated_without_progress_resets(self,request):
        request.return_value=response({"intent":"media.search","parameters":{}})
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Quiero escuchar música.").kind,"CLARIFY")
        self.assertEqual(session.handle("Eso.").kind,"CLARIFY")
        self.assertEqual(session.handle("Eso.").kind,"RESET")
        self.assertIsNone(session.resolution)
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_new_explicit_request_after_unresolved_mixed_context(self,request):
        request.side_effect=[response({"intent":"unrecognized","parameters":{}}),
                             response({"intent":"research.exchange-rate","parameters":{}})]
        session=core.Conversation(executor=Mock())
        session.handle("Música y dólar")
        self.assertEqual(session.handle("Quiero la cotización del dólar").kind,"CONFIRM")
        self.assertEqual(session.chain,["Quiero la cotización del dólar"])

    @patch("conversation_core.request_local")
    def test_no_deterministic_fallback_on_transport_error(self,request):
        request.side_effect=OSError("offline")
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Quiero la cotización del dólar").kind,"UNAVAILABLE")
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_negated_direct_fallback_still_rejected(self,request):
        request.return_value=response({"intent":"unrecognized","parameters":{}})
        session=core.Conversation(executor=Mock())
        self.assertNotEqual(session.handle("No quiero la cotización del dólar").kind,"CONFIRM")
        self.assertIsNone(session.pending)
        session.executor.assert_not_called()


class MarketTests(unittest.TestCase):
    def test_schema_optional_enum_default(self):
        state=RESOLVER.resolve("research.exchange-rate",{})
        self.assertTrue(state.complete)
        self.assertEqual(state.parameters,{"market":"all"})
        self.assertFalse(RESOLVER.valid_v2_record({"intent":"research.exchange-rate","parameters":{"market":"unknown"}}))
        schema=next(b for b in RESOLVER.output_schema()["anyOf"] if b["properties"]["intent"]["enum"]==["research.exchange-rate"])
        self.assertEqual(schema["properties"]["parameters"]["properties"]["market"]["enum"],["all","official","blue","mep"])
        self.assertNotIn("required",schema["properties"]["parameters"])

    @patch("conversation_core.request_local")
    def test_explicit_market_overrides_wrong_model_value(self,request):
        request.return_value=response({"intent":"research.exchange-rate","parameters":{"market":"mep"}})
        executor=Mock(return_value=Result("SUCCESS","fixture"))
        session=core.Conversation(executor=executor)
        self.assertEqual(session.handle("Quiero la cotización del dólar blue.").kind,"CONFIRM")
        self.assertEqual(session.pending.parameters,(("market","blue"),))
        self.assertIn("blue",core.plan_preview(session.pending))
        self.assertEqual(session.lifecycle.offer.state.parameters,{"market":"blue"})
        session.handle("sí")
        executor.assert_called_once_with(core.Plan(Intent.EXCHANGE_RATE,"",(("market","blue"),)))

    @patch("conversation_core.request_local")
    def test_model_cannot_narrow_default_market(self,request):
        request.return_value=response({"intent":"research.exchange-rate","parameters":{"market":"blue"}})
        session=core.Conversation(executor=Mock())
        self.assertEqual(session.handle("Quiero la cotización del dólar.").kind,"CONFIRM")
        self.assertEqual(session.pending,core.Plan(Intent.EXCHANGE_RATE))

    @patch("conversation_core.request_local")
    def test_unsupported_or_multiple_market_not_silently_widened(self,request):
        request.return_value=response({"intent":"research.exchange-rate","parameters":{}})
        for text in ("Quiero dólar cripto","Cotización del dólar oficial y blue"):
            session=core.Conversation(executor=Mock())
            self.assertNotEqual(session.handle(text).kind,"CONFIRM")
            session.executor.assert_not_called()

    @patch("research_agent.query_exchange_rates",return_value=Result("SUCCESS","fixture"))
    def test_specific_market_dispatch(self,agent):
        self.assertEqual(core.dispatch(core.Plan(Intent.EXCHANGE_RATE,"",(("market","mep"),))).status,"SUCCESS")
        agent.assert_called_once_with("mep")

    def test_specific_market_filters_provider_result(self):
        for market,label in (("official","Oficial"),("blue","Blue"),("mep","MEP")):
            result=research.summarize(json.dumps(records()).encode(),NOW,market)
            self.assertEqual(result.status,"SUCCESS")
            self.assertIn(label+":",result.message)
            for other in {"Oficial","Blue","MEP"}-{label}:
                self.assertNotIn(other+":",result.message)

    @patch("research_agent.fetch")
    def test_invalid_market_no_network(self,fetch):
        self.assertEqual(research.query_exchange_rates("invalid").status,"UNAVAILABLE")
        fetch.assert_not_called()


class VoiceTests(unittest.TestCase):
    def test_exact_recognized_variant_only_with_address(self):
        for text,expected in (("Albert confirma.","s"),("Albert, sí confirma.","s"),("Albert, confirmo el pedido.","s"),
                ("Albert, confirma el pedido y borra",None),
                ("confirma.",None),("Albert, ¿confirma?",None),("Albert confirma y borra",None),
                ("Albert no confirma",None),("Albert, confirmado",None),("Hola Alberto confirma",None)):
            with self.subTest(text=text):
                self.assertEqual(review_input(text,addressed(text)),expected)

    def test_variant_one_shot_with_dry_run(self):
        session=core.Conversation(executor=Mock(return_value=Result("SUCCESS","fixture")))
        with patch("conversation_core.request_local",return_value=response({"intent":"research.exchange-rate","parameters":{}})):
            heard=iter([audio("Albert quiero la cotización del dólar."),audio("Albert confirma."),
                        audio("Albert confirma."),audio("Albert deja de escuchar.")])
            code=run_active(session,lambda idle,ready:next(heard),emit=Mock())
        self.assertEqual(code,0)
        session.executor.assert_called_once_with(core.Plan(Intent.EXCHANGE_RATE))

    def test_spoken_format_removes_emoji_preserves_data(self):
        raw="¡Hola! 😄 **Dólar blue:** ARS 1.690,50 💵"
        self.assertEqual(clean_for_speech(raw),"¡Hola! Dólar blue: ARS 1.690,50")
        self.assertEqual(spoken_message(core.Turn("CHAT","¡Hola! 😊")),"¡Hola!")

    def test_spoken_format_markdown_link_preserves_label(self):
        self.assertEqual(clean_for_speech("**Fuente:** [DolarApi](https://dolarapi.com)"),"Fuente: DolarApi")
