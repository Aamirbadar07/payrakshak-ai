"""Chromium smoke checks for the public UI and the selected analysis backend.

By default test the production Worker locally. Set PAYRAKSHAK_TEST_URL to
exercise a deployment with the same fictional cases; no credentials are needed.
"""
from __future__ import annotations

import os
import re
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def test_server():
    if url := os.getenv("PAYRAKSHAK_TEST_URL"):
        yield url.rstrip("/")
        return

    # Let the OS pick a port; the development server prints the bound address.
    proc = subprocess.Popen(
        ["node", "web/scripts/preview.mjs"],
        cwd=ROOT,
        env={**os.environ, "HOST": "127.0.0.1", "PORT": "0"},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        line = proc.stdout.readline()
        match = re.search(r"(http://127\.0\.0\.1:\d+)", line)
        if not match:
            raise RuntimeError(f"Worker preview did not start: {line.strip()}")
        yield match.group(1)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)


def wait_for_health(base):
    for _ in range(12):
        try:
            with urlopen(base + "/health", timeout=4) as response:
                if response.status == 200 and b'"ok":true' in response.read().replace(b" ", b""):
                    return
        except (URLError, TimeoutError):
            time.sleep(0.5)
    raise RuntimeError("Health endpoint did not report ready.")


def run_page(browser, base, viewport):
    page = browser.new_page(viewport=viewport)
    errors = []
    page.on("pageerror", lambda exception: errors.append(str(exception)))
    response = page.goto(base + "/", wait_until="domcontentloaded")
    assert response and response.ok, "Public page must return a successful response"
    expect(page).to_have_title(re.compile("PayRakshak AI"))
    expect(page.get_by_text("Simulation only.", exact=False)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "Page overflows viewport"
    result = page.locator("#result .status")
    submit = page.get_by_role("button", name="Analyse before payment")
    scenarios = [
        ("Refund mismatch", "STOP & VERIFY", "stated intent"),
        ("Suspicious pressure", "STOP & VERIFY", "manipulative"),
        ("Wrong recipient", "REVIEW REQUIRED", "recipient names differ"),
        ("Routine payment", "NO MISMATCH FOUND", "not a safety guarantee"),
        ("Hindi intent", "STOP & VERIFY", "stated intent"),
    ]
    for button, status, explanation in scenarios:
        preset = page.get_by_role("button", name=button, exact=True)
        preset.click()
        expect(preset).to_have_attribute("aria-pressed", "true")
        expect(result).to_have_count(0)
        with page.expect_response(lambda r: r.url.endswith("/api/analyze") and r.request.method == "POST") as req:
            submit.click()
        assert req.value.ok, "The analysis should be produced by the working server"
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
    page.get_by_label("Amount").fill("125")
    expect(result).to_have_count(0)
    assert not errors, errors
    page.close()


def main():
    with test_server() as base:
        wait_for_health(base)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                for viewport in ({"width": 1440, "height": 900}, {"width": 390, "height": 844}):
                    run_page(browser, base, viewport)
                    print(f"Chromium passed at {viewport['width']}px.")
            finally:
                browser.close()


if __name__ == "__main__":
    main()
