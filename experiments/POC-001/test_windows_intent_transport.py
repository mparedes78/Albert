"""Offline native Windows loopback transport fixtures."""
import json
import subprocess
import unittest
from unittest.mock import patch
import intent_engine as ie
from albert import Intent

BODY = b'{"mock":"json"}'
TEXT = "Albert, las princesitas del panal en YouTube"
RESPONSE = json.dumps({"done": True, "message": {"role": "assistant", "content": json.dumps(
    {"intent": "media.search", "query": "las princesitas del panal"})}}).encode()


class WindowsTransportTests(unittest.TestCase):
    @patch("intent_engine.subprocess.run")
    def test_fixed_native_command(self, run):
        run.return_value.returncode = 0
        run.return_value.stdout = RESPONSE
        self.assertEqual(RESPONSE, ie.request_windows(BODY))
        args = run.call_args.args[0]
        self.assertEqual(ie.WINDOWS_CURL, args[0])
        self.assertEqual("--disable", args[1])
        self.assertEqual("--noproxy", args[2])
        self.assertEqual("*", args[3])
        self.assertEqual("http://127.0.0.1:11434/api/chat", args[-1])
        self.assertIn("@-", args)
        self.assertNotIn(BODY.decode(), args)
        self.assertEqual(BODY, run.call_args.kwargs["input"])
        self.assertFalse(run.call_args.kwargs["shell"])

    @patch("intent_engine.request_windows", return_value=RESPONSE)
    @patch("intent_engine.http.client.HTTPConnection")
    def test_fallback_only_before_post(self, factory, native):
        conn = factory.return_value
        conn.connect.side_effect = ConnectionRefusedError()
        self.assertEqual(Intent.MEDIA_SEARCH, ie.infer(TEXT).intent)
        native.assert_called_once()
        conn.request.assert_not_called()
        conn.close.assert_called_once()

    @patch("intent_engine.request_windows")
    @patch("intent_engine.http.client.HTTPConnection")
    def test_no_fallback_after_post_failure(self, factory, native):
        factory.return_value.request.side_effect = ConnectionRefusedError()
        with self.assertRaises(ConnectionRefusedError):
            ie.request_local(BODY)
        native.assert_not_called()

    @patch("intent_engine.request_windows")
    @patch("intent_engine.http.client.HTTPConnection")
    def test_no_fallback_on_http_error(self, factory, native):
        factory.return_value.getresponse.return_value.status = 500
        with self.assertRaises(ValueError):
            ie.request_local(BODY)
        native.assert_not_called()

    @patch("intent_engine.subprocess.run")
    def test_native_nonzero(self, run):
        run.return_value.returncode = 1
        with self.assertRaises(ValueError):
            ie.request_windows(BODY)

    @patch("intent_engine.subprocess.run")
    def test_native_response_bound(self, run):
        run.return_value.returncode = 0
        run.return_value.stdout = b"x" * (ie.LIMIT + 1)
        with self.assertRaises(ValueError):
            ie.request_windows(BODY)

    @patch("intent_engine.subprocess.run", side_effect=subprocess.TimeoutExpired("curl", 50))
    def test_native_timeout(self, run):
        with self.assertRaises(TimeoutError):
            ie.request_windows(BODY)

    @patch("intent_engine.subprocess.run", side_effect=FileNotFoundError())
    def test_native_unavailable(self, run):
        with self.assertRaises(FileNotFoundError):
            ie.request_windows(BODY)
