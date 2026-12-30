"""Regression for the observed homepage/search classifier contract mismatch."""
import unittest
from unittest.mock import Mock,patch

from albert import Intent,Result
from conversation_core import Conversation,Plan,infer_action,DialogueModelError
from test_conversation_r2 import response


class MediaIntentRepairTests(unittest.TestCase):
    @patch("conversation_core.request_local")
    def test_observed_queen_mismatch(self,request):
        request.return_value=response({"intent":"media.open-youtube","query":"Queen"})
        session=Conversation(executor=Mock(return_value=Result("SUCCESS","fixture")))
        turn=session.handle("Quiero escuchar Queen en YouTube.")
        self.assertEqual(turn.kind,"CONFIRM")
        self.assertIn("Queen",turn.message)
        session.executor.assert_not_called()
        session.handle("s")
        session.executor.assert_called_once_with(Plan(Intent.MEDIA_SEARCH,"Queen"))

    @patch("conversation_core.request_local")
    def test_contextual_mismatch(self,request):
        request.return_value=response({"intent":"media.open-youtube","query":"Rock"})
        self.assertEqual(infer_action(("Quiero escuchar música.","Rock."))["intent"],"media.search")

    @patch("conversation_core.request_local")
    def test_hallucinated_query_not_repaired(self,request):
        request.return_value=response({"intent":"media.open-youtube","query":"Beatles"})
        self.assertIsNone(infer_action(("Quiero escuchar Queen en YouTube.",)))

    @patch("conversation_core.request_local")
    def test_negated_request_not_repaired(self,request):
        request.return_value=response({"intent":"media.open-youtube","query":"Queen"})
        self.assertIsNone(infer_action(("No busques música de Queen en YouTube.",)))

    @patch("conversation_core.request_local")
    def test_private_playlist_not_repaired(self,request):
        request.return_value=response({"intent":"media.open-youtube","query":"Queen"})
        self.assertIsNone(infer_action(("Buscame mi playlist privada de Queen en YouTube.",)))

    @patch("conversation_core.request_local")
    def test_generic_music_not_repaired(self,request):
        request.return_value=response({"intent":"media.open-youtube","query":"música"})
        self.assertIsNone(infer_action(("Quiero escuchar música.",)))

    @patch("conversation_core.request_local")
    def test_homepage_without_search_evidence_not_repaired(self,request):
        request.return_value=response({"intent":"media.open-youtube","query":"Queen"})
        self.assertIsNone(infer_action(("Abrí YouTube, Queen.",)))

    @patch("conversation_core.request_local")
    def test_correct_homepage_unchanged(self,request):
        request.return_value=response({"intent":"media.open-youtube","query":""})
        self.assertEqual(infer_action(("Abrí YouTube.",))["intent"],"media.open-youtube")

    @patch("conversation_core.request_local")
    def test_other_invalid_intent_not_repaired(self,request):
        request.return_value=response({"intent":"hardware.status","query":"Queen"})
        with self.assertRaises(DialogueModelError):
            infer_action(("Quiero escuchar Queen en YouTube.",))

    @patch("conversation_core.request_local")
    def test_wrong_shape_not_repaired(self,request):
        request.return_value=response({"intent":"media.open-youtube","query":"Queen","extra":"x"})
        with self.assertRaises(DialogueModelError):
            infer_action(("Quiero escuchar Queen en YouTube.",))
