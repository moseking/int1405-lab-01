"""Isolated loopback app and headless browser for tests, timing and evidence."""
import os
from contextlib import contextmanager
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright
from werkzeug.serving import WSGIRequestHandler, make_server

from lab.backend.server import create_app

LAB = Path(__file__).resolve().parent
VALID = dict(username="ngocanh", email="anh@example.org",
             password="Lab01-demo", confirm_password="Lab01-demo")
CASES = {
    "valid": (VALID, set()),
    "email": (dict(VALID, email="anh@"), {"email"}),
    "username": (dict(VALID, username=""), {"username"}),
    "mismatch": (dict(VALID, confirm_password="Lab01-other"), {"confirm_password"}),
    "multiple": (dict(username="", email="anh@", password="abc", confirm_password="xyz"),
                 set(VALID)),
}


class QuietHandler(WSGIRequestHandler):
    def log_request(self, code="-", size="-"):
        pass


@contextmanager
def serve():
    app = create_app()
    http = make_server("127.0.0.1", 0, app, request_handler=QuietHandler)
    worker = Thread(target=http.serve_forever, daemon=True)
    worker.start()
    try:
        yield f"http://127.0.0.1:{http.server_port}", app.extensions["arrivals"]
    finally:
        http.shutdown()
        worker.join()
        http.server_close()


@contextmanager
def browser_lab():
    with serve() as (url, arrivals), sync_playwright() as pw:
        channel = os.getenv("LAB_BROWSER", "chrome")
        browser = pw.chromium.launch(channel=channel, headless=True)
        try:
            page = browser.new_page(viewport={"width": 1000, "height": 870},
                                    device_scale_factor=2, locale="vi-VN")
            page.set_default_timeout(12000)
            page.add_init_script("""window.measurements = [];
                window.addEventListener("registration-result",
                    e => window.measurements.push(e.detail));""")
            page.goto(url)
            yield page, url, arrivals
        finally:
            browser.close()


def submit(page, mode, data, delay=100):
    page.locator("#" + mode).click()
    page.locator("#delay").select_option(str(delay))
    for key, value in data.items():
        page.locator("#" + key).fill(value)
    page.locator("#submit").click()
    page.wait_for_function("window.measurements.length > 0")
    return page.evaluate("window.measurements.shift()")
