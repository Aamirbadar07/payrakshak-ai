"""Chromium smoke checks for the static GitHub Pages build.

browser_smoke.py cannot cover this build: it waits on /health, which a static
host does not serve, and it waits for a POST response to /api/analyze, which the
Pages bundle deliberately prevents by answering that path in-page. This script
runs the same scenarios and asserts the rendered verdict instead, and serves the
site from a /payrakshak-ai/ subpath so the project-site routing is exercised.

    npm --prefix web run pages
    python -m playwright install chromium
    python qa/pages_smoke.py
"""
from __future__ import annotations

import re
import shutil
import tempfile
import threading
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
BASE_PATH = "payrakshak-ai"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


@contextmanager
def static_server():
    """Serve site/ under /payrakshak-ai/, as a Pages project site would."""
    if not (SITE / "index.html").exists():
        raise SystemExit("site/ not built. Run: npm --prefix web run pages")
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        shutil.copytree(SITE, root / BASE_PATH)
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(root)))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/{BASE_PATH}"
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)


def run_page(browser, base, viewport):
    page = browser.new_page(viewport=viewport)
    errors = []
    page.on("pageerror", lambda exception: errors.append(str(exception)))
    # Fail loudly if the page ever reaches the network for the analysis path:
    # on a static host that request has nothing to answer it.
    page.route(
        "**/api/analyze",
        lambda route: errors.append(f"escaped to network: {route.request.url}") or route.abort(),
    )

    response = page.goto(base + "/", wait_until="domcontentloaded")
    assert response and response.ok, "Static page must return a successful response"
    expect(page).to_have_title(re.compile("PayRakshak AI"))
    expect(page.get_by_text("Simulation only.", exact=False)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "Page overflows viewport"

    result = page.locator("#result .status")
    submit = page.get_by_role("button", name="Analyse before payment")
    for button, status, explanation in (
        ("Refund mismatch", "STOP & VERIFY", "stated intent"),
        ("Suspicious pressure", "STOP & VERIFY", "manipulative"),
        ("Wrong recipient", "REVIEW REQUIRED", "recipient names differ"),
        ("Routine payment", "NO MISMATCH FOUND", "not a safety guarantee"),
        ("Hindi intent", "STOP & VERIFY", "stated intent"),
    ):
        preset = page.get_by_role("button", name=button, exact=True)
        preset.click()
        expect(preset).to_have_attribute("aria-pressed", "true")
        expect(result).to_have_count(0)
        submit.click()
        expect(result).to_have_text(status)
        expect(page.locator("#result")).to_contain_text(explanation)

    page.get_by_role("button", name="Custom scenario").click()
    intent = page.get_by_label("What do you think this payment will do?")
    intent.fill("   ")
    submit.click()
    expect(page.get_by_role("alert")).to_have_text("Describe what you intend to do.")
    intent.fill("I am expecting my money back from a cancelled purchase.")
    page.get_by_label("How did the payment situation arise?").fill("I checked the invoice from the store.")
    page.get_by_label("Amount").fill("123.45")
    submit.click()
    expect(result).to_have_text("STOP & VERIFY")
    expect(page.locator("#result")).to_contain_text("₹123.45")

    assert not errors, errors
    page.close()


def main():
    with static_server() as base:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                for viewport in ({"width": 1440, "height": 900}, {"width": 390, "height": 844}):
                    run_page(browser, base, viewport)
                    print(f"Static Pages build passed in Chromium at {viewport['width']}px.")
            finally:
                browser.close()


if __name__ == "__main__":
    main()
