"""Regression coverage for malformed model replies and bounded recovery."""
import json
import unittest
from unittest.mock import Mock, patch

from albert import Intent,Result
from conversation_core import Conversation,Plan,infer_dialogue,bounded_history,validate_reply

def reply(kind,reply="",intent="none",query=""):
    return {"kind":kind,"reply":reply,"intent":intent,"query":query}


class RecoveryTests(unittest.TestCase):
    def test_same_request_explicit_retry(self):
        model=Mock(side_effect=[reply("CLARIFY","¿Qué música?"),ValueError("incomplete"),reply("PROPOSE",intent="media.search",query="rock")])
        executor=Mock(return_value=Result("SUCCESS","fixture"))
        session=Conversation(model,executor)
        self.assertEqual(session.handle("Quiero escuchar música").kind,"CLARIFY")
        self.assertEqual(session.handle("Rock en YouTube").kind,"UNAVAILABLE")
        self.assertEqual(session.chain,["Quiero escuchar música","Rock en YouTube"])
        self.assertEqual(session.handle("reintentar").kind,"CONFIRM")
        self.assertEqual(model.call_args_list[-1],model.call_args_list[-2])
        executor.assert_not_called()
        session.handle("s")
        executor.assert_called_once_with(Plan(Intent.MEDIA_SEARCH,"rock"))

    def test_rejected_proposal_preserves_context(self):
        model=Mock(side_effect=[reply("CLARIFY","¿Qué música?"),reply("PROPOSE",intent="media.public-music"),reply("PROPOSE",intent="media.search",query="Queen")])
        executor=Mock()
        session=Conversation(model,executor)
        session.handle("Quiero escuchar música")
        self.assertEqual(session.handle("rock").kind,"REJECTED")
        self.assertEqual(session.handle("Queen").kind,"CONFIRM")
        executor.assert_not_called()

    def test_failure_revokes_old_confirmation(self):
        model=Mock(side_effect=[reply("PROPOSE",intent="media.open-youtube"),ValueError("bad"),reply("CHAT","Entiendo.")])
        executor=Mock()
        session=Conversation(model,executor)
        self.assertEqual(session.handle("Abrí YouTube").kind,"CONFIRM")
        self.assertEqual(session.handle("Mejor no").kind,"UNAVAILABLE")
        self.assertIsNone(session.pending)
        session.handle("sí")
        executor.assert_not_called()

    def test_chat_question_retains_music_chain(self):
        model=Mock(side_effect=[reply("CHAT","¿Qué género te gustaría escuchar?"),reply("PROPOSE",intent="media.search",query="rock")])
        session=Conversation(model,Mock())
        self.assertEqual(session.handle("Quiero escuchar música").kind,"CLARIFY")
        self.assertEqual(session.handle("rock").kind,"CONFIRM")

    def test_retry_without_failure(self):
        model=Mock()
        session=Conversation(model,Mock())
        self.assertEqual(session.handle("reintentar").kind,"NO_RETRY")
        model.assert_not_called()

    def test_model_action_text_ignored(self):
        data=reply("PROPOSE","Ya reproduje el video.",intent="media.search",query="rock")
        self.assertEqual(validate_reply(data)["reply"],"")

    @patch("conversation_core.request_local")
    def test_json_format_actual_configuration(self,request):
        request.return_value=json.dumps({"done":True,"message":{"role":"assistant","content":json.dumps(reply("PROPOSE",intent="media.search",query="rock"))}}).encode()
        self.assertEqual(infer_dialogue([{"role":"user","content":"Rock en YouTube"}])["query"],"rock")
        body=json.loads(request.call_args.args[0])
        self.assertEqual(body["format"],"json")
        self.assertEqual(body["options"]["repeat_penalty"],1.15)
        self.assertFalse(body["think"])

    def test_context_bound(self):
        history=[{"role":"user","content":"á"*500} for _ in range(12)]
        self.assertEqual(len(bounded_history(history)),1)
