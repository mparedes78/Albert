"""Offline dialogue, clarification, context and authorization regression tests."""
import json
import unittest
from unittest.mock import Mock,patch
from albert import Intent,Result
from conversation_core import Conversation,Plan,check_plan,infer_dialogue,dispatch,validate_reply

def chat(text):
    return {"kind":"CHAT","reply":text,"intent":"none","query":""}
def clarify(text):
    return {"kind":"CLARIFY","reply":text,"intent":"none","query":""}
def propose(intent,query=""):
    return {"kind":"PROPOSE","reply":"","intent":intent.value,"query":query}

class DialogueTests(unittest.TestCase):
    def session(self,*outputs):
        self.model=Mock(side_effect=outputs)
        self.executor=Mock(return_value=Result("SUCCESS","fixture result"))
        return Conversation(self.model,self.executor)

    def test_greeting_and_history(self):
        s=self.session(chat("Hola, ¿cómo estás?"),chat("Muy bien."))
        self.assertEqual(s.handle("Hola Albert").kind,"CHAT")
        self.assertEqual(s.handle("¿Cómo estás?").kind,"CHAT")
        history=self.model.call_args.args[0]
        self.assertEqual(history[0],{"role":"user","content":"Hola Albert"})
        self.executor.assert_not_called()

    def test_clarification_and_confirmed_literal_artist(self):
        s=self.session(clarify("¿Qué artista querés escuchar?"),propose(Intent.MEDIA_SEARCH,"Queen"))
        self.assertEqual(s.handle("Quiero escuchar música").kind,"CLARIFY")
        self.assertEqual(s.handle("Queen").kind,"CONFIRM")
        self.executor.assert_not_called()
        self.assertEqual(s.handle("sí").kind,"AGENT_RESULT")
        self.executor.assert_called_once_with(Plan(Intent.MEDIA_SEARCH,"Queen"))
        self.assertIsNone(s.pending)

    def test_no_fabricated_query(self):
        s=self.session(clarify("¿Qué artista?"),propose(Intent.MEDIA_SEARCH,"Queen"))
        s.handle("Quiero escuchar música")
        self.assertEqual(s.handle("Beatles").kind,"REJECTED")
        self.executor.assert_not_called()

    def test_cancel(self):
        s=self.session(propose(Intent.EXCHANGE_RATE))
        self.assertEqual(s.handle("Cotización del dólar").kind,"CONFIRM")
        self.assertEqual(s.handle("n").kind,"CANCELLED")
        self.executor.assert_not_called()

    def test_expiry(self):
        now=[0]
        s=Conversation(Mock(return_value=propose(Intent.EXCHANGE_RATE)),Mock(),lambda:now[0])
        s.handle("Cotización del dólar")
        now[0]=121
        self.assertEqual(s.handle("sí").kind,"EXPIRED")
        s.executor.assert_not_called()

    def test_corrected_proposal(self):
        s=self.session(clarify("¿Qué artista?"),propose(Intent.MEDIA_SEARCH,"Queen"),propose(Intent.MEDIA_SEARCH,"Beatles"))
        s.handle("Quiero escuchar música")
        s.handle("Queen")
        self.assertEqual(s.handle("Mejor Beatles").kind,"CONFIRM")
        self.executor.assert_not_called()
        s.handle("s")
        self.executor.assert_called_once_with(Plan(Intent.MEDIA_SEARCH,"Beatles"))

    def test_negation_blocks(self):
        self.assertIsNone(check_plan(propose(Intent.MEDIA_OPEN_YOUTUBE),["No abras YouTube"]))
        self.assertIsNone(check_plan(propose(Intent.MEDIA_SEARCH,"Queen"),["No busques música de Queen en YouTube"]))

    def test_unsupported_action(self):
        s=self.session(propose(Intent.MEDIA_OPEN_YOUTUBE))
        self.assertEqual(s.handle("Cerrá la ventana").kind,"REJECTED")
        self.executor.assert_not_called()

    def test_invalid_model_fails_closed(self):
        s=self.session({"kind":"PROPOSE","intent":"shell","query":"anything","reply":""})
        self.assertEqual(s.handle("Hola").kind,"UNAVAILABLE")
        self.executor.assert_not_called()

    def test_generic_music_requires_explicit_choice(self):
        self.assertIsNone(check_plan(propose(Intent.PUBLIC_MUSIC),["Quiero escuchar música"]))
        self.assertEqual(check_plan(propose(Intent.PUBLIC_MUSIC),["Poneme algo de música"]).intent,Intent.PUBLIC_MUSIC)

    def test_reset_temporal_context(self):
        s=self.session(clarify("¿Qué artista?"))
        s.handle("Quiero escuchar música")
        self.assertEqual(s.handle("borrar contexto").kind,"RESET")
        self.assertFalse(s.history)
        self.assertFalse(s.chain)

    def test_history_bounded(self):
        s=Conversation(Mock(return_value=chat("Hola")),Mock())
        for i in range(20):
            s.handle("Hola "+str(i))
        self.assertLessEqual(len(s.history),12)
        self.assertFalse(s.chain)

    def test_chain_bounded(self):
        s=Conversation(Mock(return_value=clarify("¿Podés aclararlo?")),Mock())
        for _ in range(4):
            self.assertEqual(s.handle("Quiero música").kind,"CLARIFY")
        self.assertEqual(s.handle("Queen").kind,"RESET")
        s.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_model_transport_valid(self,request):
        request.return_value=json.dumps({"done":True,"message":{"role":"assistant","content":json.dumps(chat("Hola"))}}).encode()
        self.assertEqual(infer_dialogue([{"role":"user","content":"Hola"}]),chat("Hola"))
        body=json.loads(request.call_args.args[0])
        self.assertFalse(body["stream"])
        self.assertEqual(body["messages"][-1]["content"],"Hola")

    def test_invalid_question(self):
        with self.assertRaises(ValueError):
            validate_reply(clarify("No es una pregunta"))

    @patch("media_agent.search_music",return_value=Result("LAUNCH_REQUEST_ACCEPTED","fixture"))
    def test_dispatch_uses_existing_validated_agent(self,agent):
        self.assertEqual(dispatch(Plan(Intent.MEDIA_SEARCH,"Queen")).status,"LAUNCH_REQUEST_ACCEPTED")
        agent.assert_called_once_with("Queen")
