"""System-owned media clarification and literal follow-up regression tests."""
import unittest
from unittest.mock import Mock,patch

from albert import Intent,Result
from conversation_core import Conversation,Plan,MEDIA_QUESTION,media_choice,check_plan
from test_conversation_r2 import response


class MediaSlotTests(unittest.TestCase):
    @patch("conversation_core.request_local")
    def test_generic_music_then_queen_without_another_model_call(self,request):
        request.return_value=response({"intent":"unrecognized","query":None})
        execute=Mock(return_value=Result("LAUNCH_REQUEST_ACCEPTED","Resultados abiertos. No confirmé reproducción."))
        session=Conversation(executor=execute)
        first=session.handle("Quiero escuchar música.")
        self.assertEqual(first.message,MEDIA_QUESTION)
        self.assertIn("no iniciar la reproducción",first.message)
        self.assertTrue(session.media_slot)
        proposal=session.handle("Queen.")
        self.assertEqual(proposal.kind,"CONFIRM")
        self.assertIn("Queen",proposal.message)
        self.assertFalse(session.media_slot)
        request.assert_called_once()
        execute.assert_not_called()
        session.handle("s")
        execute.assert_called_once_with(Plan(Intent.MEDIA_SEARCH,"Queen"))

    @patch("conversation_core.request_local")
    def test_no_invented_song_clarification(self,request):
        request.return_value=response({"intent":"media.search","query":"You're My Best Friend"})
        session=Conversation(executor=Mock())
        turn=session.handle("Quiero escuchar música de Queen.")
        self.assertEqual(turn.kind,"CLARIFY")
        self.assertEqual(turn.message,"¿Podés aclararme qué querés hacer?")
        self.assertIsNone(session.resolution)
        self.assertNotIn("Best Friend",turn.message)
        request.assert_called_once()
        session.executor.assert_not_called()

    def test_literal_artist_and_genre(self):
        for choice,query in [("Queen.","Queen"),("Rock","Rock"),("The Beatles","The Beatles"),("música electrónica",None)]:
            with self.subTest(choice=choice):
                plan=media_choice(("Quiero escuchar música",choice))
                self.assertEqual(None if plan is None else plan["query"],query)

    def test_ambiguous_references_not_literal_search(self):
        for choice in ("Eso", "Dale reproducí eso", "Sí.", "la que me sugeriste", "la primera", "¿Qué hora es?", "No gracias"):
            with self.subTest(choice=choice):
                self.assertIsNone(media_choice(("Quiero escuchar música",choice)))

    def test_classifier_cannot_search_reference(self):
        for query in ("eso","la que me sugeriste"):
            self.assertIsNone(check_plan({"intent":"media.search","query":query},["Quiero escuchar música",query]))

    def test_existing_privacy_and_negation_policy(self):
        for request in ("No quiero música", "Buscame mi playlist privada de música", "Quiero música de mi cuenta"):
            self.assertIsNone(media_choice((request,"Queen")))

    @patch("conversation_core.request_local")
    def test_discard_clears_slot(self,request):
        request.return_value=response({"intent":"unrecognized","query":""})
        session=Conversation(executor=Mock())
        session.handle("Quiero escuchar música.")
        self.assertTrue(session.media_slot)
        session.discard_request()
        self.assertFalse(session.media_slot)
        self.assertFalse(session.chain)
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_ambiguous_user_reply_keeps_search_clarification(self,request):
        request.side_effect=[response({"intent":"unrecognized","query":None}),
                             response({"intent":"media.search","query":"eso"})]
        session=Conversation(executor=Mock())
        session.handle("Quiero escuchar música.")
        self.assertEqual(session.handle("Dale, reproducí eso.").message,MEDIA_QUESTION)
        session.executor.assert_not_called()

    @patch("conversation_core.request_local")
    def test_non_media_chat_not_forced_to_search(self,request):
        request.return_value=response("¡Hola!")
        session=Conversation(executor=Mock())
        self.assertEqual(session.handle("Hola Albert").kind,"CHAT")
        self.assertFalse(session.media_slot)
        session.executor.assert_not_called()
