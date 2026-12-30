import unittest
from http.client import HTTPConnection
from urllib.parse import urlsplit
import json

from lab.backend.server import create_app
from lab.browser import VALID, serve


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def check(self, expected, **changes):
        payload = {**VALID, "delay_ms": 100, **changes}
        reply = self.client.post("/api/register", json=payload)
        self.assertEqual(reply.status_code, 422 if expected else 200)
        self.assertEqual(set(reply.json["errors"]), expected)
        self.assertEqual(reply.json["ok"], not expected)
        self.assertGreaterEqual(reply.json["processing_ms"], 0)
        self.assertNotIn(VALID["password"], reply.get_data(as_text=True))

    def test_valid(self):
        self.check(set())

    def test_invalid_email(self):
        self.check({"email"}, email="anh@")

    def test_blank_username(self):
        self.check({"username"}, username="   ")

    def test_password_mismatch(self):
        self.check({"confirm_password"}, confirm_password="Another-demo")

    def test_short_password(self):
        self.check({"password"}, password="abc", confirm_password="abc")

    def test_all_fields_invalid(self):
        self.check(set(VALID), username="", email=None, password=[], confirm_password=1)

    def test_missing_fields(self):
        response = self.client.post("/api/register", json={"delay_ms": 100})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(set(response.json["errors"]), set(VALID))

    def test_malformed_json(self):
        for data in ["null", "[1]", "{"]:
            with self.subTest(data=data):
                r = self.client.post("/api/register", data=data, content_type="application/json")
                self.assertEqual(r.status_code, 400)

    def test_wrong_media_type(self):
        self.assertEqual(self.client.post("/api/register", data=VALID).status_code, 415)

    def test_delay_must_be_supported_integer(self):
        for value in [True, -1, 2000, "100", 100.0, []]:
            with self.subTest(value=value):
                r = self.client.post("/api/register", json=dict(VALID, delay_ms=value))
                self.assertEqual(r.status_code, 400)

    def test_direct_http_ignores_client_claims(self):
        with serve() as (url, arrivals):
            conn = HTTPConnection(urlsplit(url).netloc, timeout=5)
            try:
                body = dict(VALID, email="anh@", delay_ms=100, validated=True, ok=True)
                conn.request("POST", "/api/register", json.dumps(body),
                             {"Content-Type": "application/json"})
                r = conn.getresponse()
                result = json.loads(r.read())
                self.assertEqual(r.status, 422)
                self.assertFalse(result["ok"])
                self.assertEqual(set(result["errors"]), {"email"})
                self.assertEqual(arrivals.total, 1)
            finally:
                conn.close()


if __name__ == "__main__":
    unittest.main()
