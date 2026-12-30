import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from run_service_v3 import blank_state, correct, cmd, evaluate, one_request, parse_event, request_body

class TestService(unittest.TestCase):
    def test_fixed_answers(self):
        self.assertTrue(correct("P01"," 42\n")); self.assertFalse(correct("P01","The answer is 42"))
        self.assertTrue(correct("P02","CAT")); self.assertFalse(correct("P02","cat"))
        self.assertTrue(correct("P03",' { "status" : "ok" } '))
        for invalid in ('{"status":"ok","status":"ok"}','{"status":"ok","x":1}','```json\n{"status":"ok"}\n```','{"status":true}'):
            self.assertFalse(correct("P03",invalid))
    def test_profile(self):
        for mode,ngl in (("cpu","0"),("gpu","99"),("hybrid","19")):
            args=cmd(mode,19931)
            self.assertEqual(args[args.index("-ngl")+1],ngl)
            self.assertEqual(args[args.index("--host")+1],"127.0.0.1")
            self.assertIn("--no-cache-prompt",args)
            self.assertEqual(args[args.index("--reasoning")+1],"off")
        self.assertEqual(request_body("P01")["max_tokens"],32)
    def complete(self):
        s=blank_state()
        parse_event(s,json.dumps({"choices":[{"delta":{"role":"assistant"}}]}),0.01)
        parse_event(s,json.dumps({"choices":[{"delta":{"content":"4"}}]}),0.02)
        parse_event(s,json.dumps({"choices":[{"delta":{"content":"2"},"finish_reason":"stop"}]}),0.04)
        parse_event(s,json.dumps({"choices":[],"usage":{"prompt_tokens":20,"completion_tokens":2}}),0.05)
        parse_event(s,"[DONE]",0.06)
        return s
    def test_stream_valid(self):
        s=self.complete(); self.assertEqual(s["ttft_s"],0.02); self.assertTrue(evaluate("P01",s)["valid"])
    def test_missing_usage(self):
        s=self.complete(); s["usage"]=None; self.assertFalse(evaluate("P01",s)["valid"])
    def test_unexpected_reasoning(self):
        s=self.complete(); s["unexpected"]=True; self.assertFalse(evaluate("P01",s)["valid"])
    def test_bad_finish(self):
        s=self.complete(); s["finish"]="length"; self.assertFalse(evaluate("P01",s)["valid"])
    def test_cache_and_missing_done(self):
        s=self.complete(); s["usage"]["prompt_tokens_details"]={"cached_tokens":3}; self.assertFalse(evaluate("P01",s)["valid"])
        s=self.complete(); s["done"]=False; self.assertFalse(evaluate("P01",s)["valid"])
    def test_loopback_mock(self):
        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                payload=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                assert payload["cache_prompt"] is False
                self.send_response(200); self.send_header("Content-Type","text/event-stream"); self.end_headers()
                for event in ({"choices":[{"delta":{"content":"42"},"finish_reason":"stop"}]},
                              {"choices":[],"usage":{"prompt_tokens":20,"completion_tokens":1}}):
                    self.wfile.write(("data: "+json.dumps(event)+"\n\n").encode())
                self.wfile.write(b"data: [DONE]\n\n")
            def log_message(self,*a): pass
        http=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        thread=threading.Thread(target=http.serve_forever,daemon=True); thread.start()
        try:
            with tempfile.TemporaryDirectory() as d:
                r=one_request(http.server_port,"P01","warm",1,Path(d),threading.Event())
                self.assertTrue(r["valid"],r)
                self.assertTrue((Path(d)/"requests.jsonl").exists())
        finally:
            http.shutdown(); http.server_close(); thread.join()

if __name__=="__main__": unittest.main()
