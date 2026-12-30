"""Serve the lab and validate every registration independently of JavaScript."""
import json
import re
import time
from pathlib import Path
from threading import Lock

from flask import Flask, request, send_from_directory

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"
EMAIL = re.compile(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+")
DELAYS = (100, 300, 500)


class Arrivals:
    """Count received registration POSTs only, independent of browser counters."""

    def __init__(self):
        self._lock = Lock()
        self._total = 0

    def record(self):
        with self._lock:
            self._total += 1
            return self._total

    @property
    def total(self):
        with self._lock:
            return self._total


def validate(fields):
    def field(key):
        value = fields.get(key)
        return value if isinstance(value, str) else ""

    errors = {}
    if not field("username").strip():
        errors["username"] = "Hãy nhập tên người dùng."
    if not EMAIL.fullmatch(field("email").strip()):
        errors["email"] = "Email cần có dạng ten@example.org."
    password = field("password")
    if len(password) < 8:
        errors["password"] = "Mật khẩu cần ít nhất 8 ký tự."
    if not field("confirm_password") or field("confirm_password") != password:
        errors["confirm_password"] = "Mật khẩu xác nhận chưa khớp."
    return errors


def create_app():
    app = Flask(__name__, static_folder=str(FRONTEND), static_url_path="/assets")
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    app.json.ensure_ascii = False
    arrivals = Arrivals()
    app.extensions["arrivals"] = arrivals

    @app.get("/")
    def index():
        return send_from_directory(FRONTEND, "index.html")

    @app.errorhandler(413)
    def too_large(_error):
        return {"ok": False, "errors": {"form": "Dữ liệu vượt quá 16 KiB."}}, 413

    @app.post("/api/register")
    def register():
        arrival_id = arrivals.record()
        if not request.is_json:
            return {"ok": False, "errors": {"form": "Cần gửi JSON."}}, 415
        body = request.get_data(cache=False)
        start = time.perf_counter_ns()
        try:
            fields = json.loads(body)
        except (ValueError, RecursionError):
            fields = None
        if not isinstance(fields, dict):
            return {"ok": False, "errors": {"form": "Cần một đối tượng JSON."}}, 400
        delay = fields.get("delay_ms", 300)
        if type(delay) is not int or delay not in DELAYS:
            return {"ok": False, "errors": {"form": "Độ trễ không hợp lệ."}}, 400

        errors = validate(fields)
        # Measure parsing and validation only. Emulate one extra wait per round trip.
        processing_ms = (time.perf_counter_ns() - start) / 1_000_000
        time.sleep(delay / 1000)
        return {
            "ok": not errors, "errors": errors, "arrival_id": arrival_id,
            "processing_ms": processing_ms, "delay_ms": delay,
        }, 422 if errors else 200

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
