import unittest
from lab.backend.server import create_app, validate
from lab.browser import VALID


class BoundaryTests(unittest.TestCase):
    def test_oversized_request_rejected(self):
        response = create_app().test_client().post("/api/register", json=dict(VALID, extra="x"*16384))
        self.assertEqual(response.status_code, 413)
        self.assertFalse(response.json["ok"])

    def test_unicode_length_and_wrong_type(self):
        for size in (7, 8):
            secret = "🍀" * size
            errors = validate(dict(VALID, password=secret, confirm_password=secret))
            self.assertEqual("password" in errors, size < 8)
        self.assertIn("username", validate(dict(VALID, username=["x"])))
