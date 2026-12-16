"""Exercise the local HTTP contract through an ephemeral port."""
import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

from app import Handler


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def call(self, path, method="GET", body=None, content_type="application/json"):
        conn = HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        try:
            conn.request(method, path, body, {"Content-Type": content_type})
            response = conn.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            conn.close()

    def test_page_health_head_and_not_found(self):
        status, headers, body = self.call("/")
        self.assertEqual(status, 200)
        self.assertIn(b"PayRakshak AI", body)
        self.assertIn("sha256-", headers["Content-Security-Policy"])
        self.assertEqual(self.call("/", "HEAD")[2], b"")
        status, _, body = self.call("/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["ok"])
        self.assertEqual(self.call("/unknown")[0], 404)
        self.assertEqual(self.call("/api/analyze")[0], 405)

    def test_analyze_post(self):
        status, headers, body = self.call("/api/analyze", "POST", json.dumps({
            "intent": "I am expecting my money back",
            "context": "The caller is asking for my secret PIN",
            "operation": "send",
            "amount": "100.25",
        }))
        self.assertEqual(status, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        data = json.loads(body)
        self.assertEqual(data["level"], "STOP & VERIFY")
        self.assertEqual(data["amount"], 100.25)

    def test_invalid_json_and_invalid_scenarios(self):
        base = {"intent": "Fictional rent", "operation": "send", "amount": 100}
        payloads = ["not json", "[]", '{"amount":NaN}', '{"amount":Infinity}']
        for changes in [
            {"operation": "transfer"}, {"intent": " "}, {"amount": True}, {"amount": "1e3"},
            {"amount": 0}, {"amount": 1.001}, {"amount": 1000001}, {"amount": 10**400},
            {"context": ["not a string"]}, {"intent": "x" * 2001}, {"recipient": "a" * 91},
        ]:
            payloads.append(json.dumps({**base, **changes}))
        for payload in payloads:
            with self.subTest(payload=payload[:90]):
                status, _, body = self.call("/api/analyze", "POST", payload)
                self.assertEqual(status, 400)
                self.assertIn("error", json.loads(body))

    def test_body_and_media_type_limits(self):
        self.assertEqual(self.call("/api/analyze", "POST", "x" * 18001)[0], 413)
        self.assertEqual(self.call("/api/analyze", "POST", "{}", "text/plain")[0], 415)
