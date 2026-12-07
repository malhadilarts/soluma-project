import io
import json
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from soluma.bridge import Bridge, build_messages, discover, self_test, self_test_passed
from soluma.cli import main


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_json(self, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.send_json({"data": [{"id": "test-model"}]})

    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0))
        self.server.payload = json.loads(self.rfile.read(size))
        self.send_json({"choices": [{"message": {"content": "SOLUMA"}}]})


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def test_chat_and_payload(self):
        bridge, model = discover(self.url, 5)
        answer = bridge.chat(model, "question", "reference", history=[{"role": "user", "content": "earlier"}])
        self.assertEqual(answer, "SOLUMA")
        payload = self.server.payload
        self.assertEqual(payload["model"], "test-model")
        self.assertEqual(payload["messages"][-1]["content"], "question")
        self.assertEqual(payload["messages"][-2]["content"], "earlier")
        self.assertIn("untrusted", payload["messages"][1]["content"])

    def test_build_messages_refuses_goals(self):
        messages = build_messages("hello")
        self.assertEqual(messages[0]["role"], "system")
        self.assertIn("Never set your own goals", messages[0]["content"])

    def test_self_test(self):
        bridge, model = discover(self.url, 5)
        self.assertEqual(self_test(bridge, model), "SOLUMA")

    def test_self_test_helper(self):
        self.assertTrue(self_test_passed("SOLUMA."))
        self.assertTrue(self_test_passed("sOLuma"))
        self.assertFalse(self_test_passed("I'm sorry for any confusion"))

    def test_unknown_model_rejected(self):
        with self.assertRaises(RuntimeError):
            discover(self.url, 5, "missing")

    def test_remote_and_malformed_rejected(self):
        for url in (
            "https://example.com/v1",
            "http://localhost/v1",
            "http://127.0.0.1/v1?x=1",
            "http://user:pass@127.0.0.1:8080/v1",
            "http://127.0.0.1:8080/other",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                Bridge(url)

    def test_cli_failure_exit_code(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(main(["--base-url", "http://example.com/v1", "--task", "x"]), 1)

    def test_cli_selftest_exit_code(self):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(main(["--base-url", self.url, "--self-test"]), 0)


if __name__ == "__main__":
    unittest.main()
