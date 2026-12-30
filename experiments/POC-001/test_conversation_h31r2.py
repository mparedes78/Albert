"""Null-query normalization for non-action classifier records only."""
import unittest
from unittest.mock import Mock,patch

from conversation_core import Conversation,DialogueModelError,infer_action
from test_conversation_r2 import response


class NullQueryTests(unittest.TestCase):
    @patch("conversation_core.request_local")
    def test_absent_query_variants_no_proposal(self,request):
        for query in ("",None):
            with self.subTest(query=query):
                request.return_value=response({"intent":"unrecognized","query":query})
                self.assertIsNone(infer_action(("Quiero escuchar música.",)))

    @patch("conversation_core.request_local")
    def test_null_query_clarification_then_proposal(self,request):
        request.side_effect=[response({"intent":"unrecognized","query":None})]
        session=Conversation(executor=Mock())
        first=session.handle("Quiero escuchar música.")
        self.assertEqual(first.kind,"CLARIFY")
        self.assertIn("artista",first.message)
        self.assertEqual(session.chain,["Quiero escuchar música."])
        self.assertEqual(session.handle("Queen").kind,"CONFIRM")
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_action_null_query_not_accepted(self,request):
        for intent in ("media.search","media.open-youtube","hardware.status","research.exchange-rate"):
            with self.subTest(intent=intent):
                request.return_value=response({"intent":intent,"query":None})
                with self.assertRaises(DialogueModelError):
                    infer_action(("Quiero escuchar música.",))

    @patch("conversation_core.request_local")
    def test_unknown_null_query_not_accepted(self,request):
        request.return_value=response({"intent":"shell","query":None})
        with self.assertRaises(DialogueModelError):
            infer_action(("Quiero escuchar música.",))

    @patch("conversation_core.request_local")
    def test_nonempty_unrecognized_query_not_accepted(self,request):
        for query in ("Queen",False,0,[],{}):
            with self.subTest(query=query):
                request.return_value=response({"intent":"unrecognized","query":query})
                with self.assertRaises(DialogueModelError):
                    infer_action(("Quiero escuchar música.",))

    @patch("conversation_core.request_local")
    def test_extra_fields_not_accepted(self,request):
        request.return_value=response({"intent":"unrecognized","query":None,"extra":"unexpected"})
        with self.assertRaises(DialogueModelError):
            infer_action(("Quiero escuchar música.",))
