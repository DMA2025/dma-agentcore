import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

from dma_agentcore.cli import main
from dma_agentcore.gateway import ANYLLM, ANYLLM_CODEX, MAX_BODY, GatewayError, gateway_model

REPLY = {"status": "completed", "output": [
    {"type": "message", "content": [{"type": "output_text", "text": "OK"}]}
]}
CHAT = {"choices": [{"finish_reason": "stop", "message": {"content": "OK"}}]}


@patch.dict(os.environ, {"ANYLLM_API_KEY": "test-only-credential"}, clear=True)
class TransportTests(unittest.TestCase):
    def stub(self, body, content_type="application/json"):
        patcher = patch("urllib.request.build_opener")
        opener = patcher.start()
        self.addCleanup(patcher.stop)
        response = opener.return_value.open.return_value.__enter__.return_value
        response.headers.get_content_type.return_value = content_type
        response.read.return_value = body
        return opener.return_value.open

    def test_json_and_request(self):
        send = self.stub(json.dumps(REPLY).encode())
        client = gateway_model(ANYLLM, "test", max_output_tokens=32)
        self.assertNotIn("test-only-credential", repr(client))
        self.assertEqual(client("hello"), "OK")
        request = send.call_args.args[0]
        self.assertEqual(request.full_url, ANYLLM + "/responses")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-only-credential")
        data = json.loads(request.data)
        self.assertEqual(data["max_output_tokens"], 32)
        self.assertFalse(data["store"])
        send.assert_called_once()

    def test_event_stream(self):
        event = {"type": "response.completed", "response": REPLY}
        raw = ": comment\r\n\r\nevent: response.completed\r\ndata: " + json.dumps(event)
        self.stub((raw + "\r\n\r\ndata: [DONE]\r\n\r\n").encode(), "text/event-stream")
        self.assertEqual(gateway_model(ANYLLM_CODEX, "test")("hello"), "OK")

    def test_chat(self):
        send = self.stub(json.dumps(CHAT).encode())
        self.assertEqual(gateway_model(ANYLLM, "test", protocol="chat")("hello"), "OK")
        request = send.call_args.args[0]
        self.assertEqual(request.full_url, ANYLLM + "/chat/completions")
        self.assertEqual(json.loads(request.data)["messages"][0]["content"], "hello")

    def test_refuses_bad_or_incomplete_output(self):
        for body, mime in (
            (b'{}', "application/json"), (b'invalid', "application/json"),
            (b'data: [DONE]', "text/event-stream"), (b'x' * (MAX_BODY + 1), "application/json"),
            (b'data: {"type":"response.failed"}', "text/event-stream"),
            (b'<html>OK</html>', "text/html"),
            (b'{"status":"incomplete"}', "application/json"),
        ):
            with self.subTest(mime=mime):
                self.stub(body, mime)
                with self.assertRaises(GatewayError):
                    gateway_model(ANYLLM, "test")("hello")

    def test_refuses_untrusted_urls(self):
        for url in ("http://anyllm.pro/v1", "https://anyllm.pro.evil.example/v1",
                    "https://user@anyllm.pro/v1", ANYLLM + "?x", ANYLLM + "#x",
                    ANYLLM + "/../other", ANYLLM + "\n", "https://anyllm.pro:65537/v1"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                gateway_model(url, "test")

    def test_refuses_unsafe_limits(self):
        for limit in (True, 0, 9000):
            with self.assertRaises(ValueError):
                gateway_model(ANYLLM, "test", max_output_tokens=limit)

    def test_redacted_http_error_no_retry(self):
        send = self.stub(b"")
        send.side_effect = HTTPError(ANYLLM, 403, "private", {}, io.BytesIO(b"forbidden private"))
        error = io.StringIO()
        with redirect_stderr(error):
            self.assertEqual(main(["check", "--live"]), 1)
        self.assertIn("HTTP 403", error.getvalue())
        self.assertNotIn("private", error.getvalue())
        send.assert_called_once()

    def test_cli_does_not_accept_arbitrary_success(self):
        self.stub(json.dumps(REPLY).replace("OK", "no").encode())
        with redirect_stderr(io.StringIO()):
            self.assertEqual(main(["check", "--live"]), 1)

    def test_cli_demo_offline(self):
        with patch("urllib.request.build_opener") as send, redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["demo"]), 0)
        self.assertIn("Sannu daga Damaturu", out.getvalue())
        send.assert_not_called()

    def test_redirect_refused(self):
        from dma_agentcore.gateway import _NoRedirect
        self.assertIsNone(_NoRedirect().redirect_request(MagicMock(), None, 302, "", {}, "https://example.org"))
