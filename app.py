"""Local-only HTTP server for the PayRakshak AI portfolio simulator."""
from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import re
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from intent_model import CONTEXT, INTENT, analyze
from normalize import trim

BASE = Path(__file__).resolve().parent
MAX_BODY_BYTES = 18_000
TRAINING_EXAMPLES = sum(map(len, INTENT.values())) + sum(map(len, CONTEXT.values()))
HTML = (BASE / "index.html").read_bytes()
AMOUNT = re.compile(r"[0-9]+(?:\.[0-9]{1,2})?")


def _asset_hashes(tag: bytes) -> str:
    """Permit exactly the bundled inline script and stylesheet."""
    contents = re.findall(b"<" + tag + b">([\\s\\S]*?)</" + tag + b">", HTML)
    return " ".join(
        "'sha256-" + base64.b64encode(hashlib.sha256(item).digest()).decode() + "'"
        for item in contents
    )


CSP = (
    f"default-src 'none'; script-src {_asset_hashes(b'script')}; "
    f"style-src {_asset_hashes(b'style')}; connect-src 'self'; "
    "base-uri 'none'; form-action 'none'; frame-ancestors 'self'"
)


class InvalidScenario(ValueError):
    """An expected user input problem, safe to return to the client."""


def parse_scenario(data: object) -> dict:
    if not isinstance(data, dict):
        raise InvalidScenario("Enter a valid JSON scenario.")
    values = {}
    for key, maximum in (("intent", 2000), ("context", 2000), ("recipient", 90), ("expected", 90)):
        value = data.get(key)
        if value is None:
            value = ""
        if not isinstance(value, str) or len(value.encode("utf-16-le", errors="surrogatepass")) // 2 > maximum:
            raise InvalidScenario("Keep text fields within their character limits.")
        values[key] = trim(value)

    if not values["intent"]:
        raise InvalidScenario("Describe what you intend to do.")

    operation = data.get("operation")
    if operation not in ("send", "receive"):
        raise InvalidScenario("Choose a simulated payment direction.")

    value = data.get("amount")
    if isinstance(value, str) and AMOUNT.fullmatch(value.strip()):
        value = float(value)
    elif type(value) not in (int, float):
        value = 0
    if not (
        1 <= value <= 1_000_000 and math.isfinite(value)
        and abs(value * 100 - round(value * 100)) <= 1e-6
    ):
        raise InvalidScenario("Enter an amount from ₹1 to ₹10,00,000 with up to two decimal places.")

    return {**values, "operation": operation, "amount": value}


def reject_non_json_number(_: str) -> None:
    raise ValueError("Non-finite literal")


class Handler(BaseHTTPRequestHandler):
    """No request-body logging or persistence; use this server only on loopback."""

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def _send(self, status, body, content_type, extra=None):
        self.send_response(status)
        for key, value in {
            "Content-Type": content_type,
            "Content-Length": str(len(body)),
            "Cache-Control": "no-store",
            "Content-Security-Policy": CSP,
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
            **(extra or {}),
        }.items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def send_json(self, data, status=HTTPStatus.OK, extra=None):
        self._send(status, json.dumps(data, ensure_ascii=True).encode(), "application/json; charset=utf-8", extra)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/":
            self._send(HTTPStatus.OK, HTML, "text/html; charset=utf-8")
        elif path == "/health":
            self.send_json({"ok": True, "model": "tfidf-logistic-regression", "samples": TRAINING_EXAMPLES})
        elif path == "/favicon.ico":
            self._send(HTTPStatus.NO_CONTENT, b"", "image/x-icon")
        elif path == "/api/analyze":
            self.send_json({"error": "Use POST to analyse a scenario."}, HTTPStatus.METHOD_NOT_ALLOWED, {"Allow": "POST"})
        else:
            self.send_json({"error": "Not found."}, HTTPStatus.NOT_FOUND)

    do_HEAD = do_GET

    def do_POST(self):
        if urlsplit(self.path).path != "/api/analyze":
            self.send_json({"error": "Method not allowed."}, HTTPStatus.METHOD_NOT_ALLOWED, {"Allow": "GET, HEAD"})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json({"error": "Send a JSON scenario."}, HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length > MAX_BODY_BYTES:
            self.send_json({"error": "Scenario is too large."}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            return
        if length <= 0:
            self.send_json({"error": "Enter a valid JSON scenario."}, HTTPStatus.BAD_REQUEST)
            return
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"), parse_constant=reject_non_json_number)
        except (ValueError, UnicodeError, RecursionError, TimeoutError):
            self.send_json({"error": "Enter a valid JSON scenario."}, HTTPStatus.BAD_REQUEST)
            return
        try:
            self.send_json(analyze(**parse_scenario(data)))
        except InvalidScenario as exc:
            self.send_json({"error": str(exc)}, HTTPStatus.BAD_REQUEST)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"PayRakshak AI: http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
