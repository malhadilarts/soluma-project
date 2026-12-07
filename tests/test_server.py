import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from soluma.server import ServerManager


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        body = b'{"data":[{"id":"test-model"}]}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class ServerManagerTests(unittest.TestCase):
    def test_missing_executable_and_model_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            manager = ServerManager(Path(tmp))
            with self.assertRaises(ValueError):
                manager.start("missing.exe", "missing.gguf")

    def test_endpoint_probe(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{server.server_port}/v1"
            self.assertTrue(ServerManager.endpoint_up(url))
            self.assertFalse(ServerManager.endpoint_up("http://127.0.0.1:1/v1", 0.2))
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)


if __name__ == "__main__":
    unittest.main()
