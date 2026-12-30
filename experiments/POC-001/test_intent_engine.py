"""Offline tests: no live LLM, browser or network."""
import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch
from albert import CognitiveCore, Intent, Result, main
import intent_engine as ie
import media_agent as media

COMMAND = "Albert, las princesitas del panal en YouTube"
PROPOSAL = {"intent": "media.search", "query": "las princesitas del panal"}


class IntentEngineTests(unittest.TestCase):
    def test_literal_public_query(self):
        self.assertEqual(ie.Request(Intent.MEDIA_SEARCH, PROPOSAL["query"]), ie.authorize(COMMAND, PROPOSAL))

    def test_artist_shorthand(self):
        self.assertEqual(Intent.MEDIA_SEARCH, ie.authorize("Albert, poneme Queen", {"intent":"media.search","query":"Queen"}).intent)

    def test_model_invented_query_refused(self):
        self.assertEqual(Intent.UNRECOGNIZED, ie.authorize(COMMAND, dict(PROPOSAL, query="unrelated")).intent)

    def test_url_and_shell_text_refused(self):
        for q in ["https://example.org", "Queen'; calc", "Queen & exit", "Queen\nfoo"]:
            self.assertFalse(ie.safe_query(q))

    def test_extra_field_refused(self):
        self.assertEqual(Intent.UNRECOGNIZED, ie.authorize(COMMAND, dict(PROPOSAL, command="arbitrary")).intent)

    def test_wrong_domain_refused(self):
        self.assertEqual(Intent.UNRECOGNIZED, ie.authorize(COMMAND, {"intent":"hardware.status","query":""}).intent)

    def test_other_requests_refused(self):
        for text in ("Albert, no pongas Queen en YouTube", "Albert, borra Queen en YouTube",
                     "Albert, poneme mi lista Queen en YouTube", "Albert, decime la RAM y poneme Queen en YouTube",
                     "Albert, buscame Queen"):
            self.assertEqual(Intent.UNRECOGNIZED, ie.authorize(text, {"intent":"media.search","query":"Queen"}).intent)

    def test_read_only_domains(self):
        for text, intent in (("Albert, qué VRAM tenemos", Intent.HARDWARE), ("Albert, a cuánto los dólares", Intent.EXCHANGE_RATE)):
            self.assertEqual(intent, ie.authorize(text, {"intent":intent.value,"query":""}).intent)

    def test_duplicate_object_rejected(self):
        with self.assertRaises(ValueError):
            ie.decode('{"intent":"media.search","intent":"hardware.status","query":""}')

    @patch("intent_engine.http.client.HTTPConnection")
    def test_local_structured_request(self, factory):
        conn = factory.return_value
        response = conn.getresponse.return_value
        response.status=200
        response.read.return_value=json.dumps({"done":True,"message":{"role":"assistant","content":json.dumps(PROPOSAL)}}).encode()
        self.assertEqual(Intent.MEDIA_SEARCH, ie.infer(COMMAND).intent)
        factory.assert_called_once_with("127.0.0.1",11434,timeout=45)
        self.assertEqual(("POST","/api/chat"),conn.request.call_args.args)
        payload=json.loads(conn.request.call_args.kwargs["body"])
        self.assertEqual("qwen3:8b",payload["model"])
        self.assertEqual(ie.SCHEMA,payload["format"])
        self.assertFalse(payload["think"])
        conn.close.assert_called_once()

    @patch("intent_engine.http.client.HTTPConnection")
    def test_http_failure(self,factory):
        factory.return_value.getresponse.return_value.status=404
        with self.assertRaises(ValueError):
            ie.infer(COMMAND)

    @patch("intent_engine.http.client.HTTPConnection")
    def test_oversized_response(self,factory):
        response=factory.return_value.getresponse.return_value
        response.status=200
        response.read.return_value=b"b"*(ie.LIMIT+1)
        with self.assertRaises(ValueError):
            ie.infer(COMMAND)

    def test_core_dispatch(self):
        search=Mock(return_value=Result("LAUNCH_REQUEST_ACCEPTED","fixture"))
        core=CognitiveCore({Intent.MEDIA_SEARCH:search},lambda text:ie.Request(Intent.MEDIA_SEARCH,PROPOSAL["query"]))
        self.assertEqual("LAUNCH_REQUEST_ACCEPTED",core.execute(COMMAND).status)
        search.assert_called_once_with(PROPOSAL["query"])

    def test_core_reauthorizes(self):
        search=Mock()
        core=CognitiveCore({Intent.MEDIA_SEARCH:search},lambda text:ie.Request(Intent.MEDIA_SEARCH,"unknown"))
        self.assertEqual("UNRECOGNIZED",core.execute(COMMAND).status)
        search.assert_not_called()

    def test_missing_model_no_dispatch(self):
        search=Mock()
        core=CognitiveCore({Intent.MEDIA_SEARCH:search},Mock(side_effect=ConnectionRefusedError()))
        self.assertEqual("UNAVAILABLE",core.execute(COMMAND).status)
        search.assert_not_called()

    def test_known_intents_skip_model(self):
        model=Mock()
        core=CognitiveCore({Intent.PUBLIC_MUSIC:Mock(return_value=Result("SUCCESS","fixture"))},model)
        self.assertEqual("SUCCESS",core.execute("Albert, poneme música").status)
        model.assert_not_called()

    @patch("media_agent.subprocess.run")
    def test_url_is_fixed_and_encoded(self,run):
        run.return_value.returncode=0
        result=media.search_music("Guns N' Roses")
        self.assertEqual("LAUNCH_REQUEST_ACCEPTED",result.status)
        script=run.call_args.args[0][-1]
        self.assertIn("https://www.youtube.com/results?search_query=Guns%20N%27%20Roses",script)
        self.assertIn("no seleccioné",result.message)
        self.assertFalse(run.call_args.kwargs["shell"])

    @patch("media_agent.subprocess.run")
    def test_bad_query_no_launch(self,run):
        self.assertEqual("UNRECOGNIZED",media.search_music("https://example.org").status)
        run.assert_not_called()

    @patch("intent_engine.infer",return_value=ie.Request(Intent.MEDIA_SEARCH,PROPOSAL["query"]))
    @patch("media_agent.search_music",return_value=Result("LAUNCH_REQUEST_ACCEPTED","fixture"))
    def test_cli_llm(self,search,model):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0,main(["--llm",COMMAND]))
        search.assert_called_once_with(PROPOSAL["query"])
        model.assert_called_once_with(COMMAND)
