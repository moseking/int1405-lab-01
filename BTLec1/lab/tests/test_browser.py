import unittest

from lab.browser import CASES, VALID, browser_lab, submit


class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page, cls.url, cls.counter = cls.enterClassContext(browser_lab())

    def setUp(self):
        self.page.goto(self.url)
        self.requests = []
        def record(request):
            if request.method == "POST":
                self.requests.append(request.url)
        self.page.on("request", record)
        self.addCleanup(self.page.remove_listener, "request", record)

    def test_local_blocks_all_invalid_cases(self):
        before = self.counter.total
        for case, (data, expected) in CASES.items():
            if not expected:
                continue
            with self.subTest(case=case):
                row = submit(self.page, "local", data)
                self.assertEqual(set(row["error_fields"]), expected)
                self.assertEqual(row["blocked"], 1)
                self.assertEqual(row["sent"], 0)
                for key in ("http_ms", "processing_ms", "sent_at", "received_at", "status"):
                    self.assertIsNone(row[key])
                for key in expected:
                    self.assertTrue(self.page.locator("#" + key + "-error").inner_text())
        self.assertEqual(self.page.locator("#blocked").inner_text(), "4")
        self.assertEqual(self.counter.total, before)
        self.assertEqual(self.requests, [])

    def test_local_short_password_only(self):
        data = dict(VALID, password="123", confirm_password="123")
        result = submit(self.page, "local", data)
        self.assertEqual(result["error_fields"], ["password"])
        self.assertEqual(self.requests, [])

    def test_traditional_sends_invalid(self):
        before = self.counter.total
        result = submit(self.page, "traditional", CASES["email"][0])
        self.assertEqual(result["status"], 422)
        self.assertEqual(result["arrival_id"], before + 1)
        self.assertEqual(self.counter.total, before + 1)
        self.assertEqual(self.requests, [self.url + "/api/register"])
        self.assertTrue(self.page.locator("#email-error").inner_text())

    def test_valid_both_modes_and_reset(self):
        before = self.counter.total
        for mode in ("traditional", "local"):
            result = submit(self.page, mode, VALID)
            self.assertEqual(result["status"], 200)
            self.assertGreater(result["http_ms"], 0)
            self.assertIsNotNone(result["processing_ms"])
            self.assertTrue(result["sent_at"] and result["received_at"])
        self.assertEqual(self.counter.total - before, 2)
        self.assertEqual(len(self.requests), 2)
        for name in ("sent", "received", "attempts"):
            self.assertEqual(self.page.locator("#" + name).inner_text(), "2")
        self.page.locator("#reset").click()
        self.assertEqual(self.page.locator("#sent").inner_text(), "0")

    def test_direct_probe(self):
        self.page.goto(self.url + "/assets/probe.html")
        with self.page.expect_response(self.url + "/api/register") as info:
            self.page.locator("#probe").click()
        self.assertEqual(info.value.status, 422)
        self.assertEqual(list(info.value.json()["errors"]), ["email"])

    def test_offline_after_load(self):
        self.page.context.set_offline(True)
        try:
            bad = submit(self.page, "local", CASES["email"][0])
            self.assertEqual(bad["blocked"], 1)
            self.assertEqual(self.requests, [])
            good = submit(self.page, "local", VALID)
            self.assertIn("failure", good)
            self.assertIsNone(good["status"])
            self.assertIsNone(good["arrival_id"])
            self.assertIn("Chưa xác nhận", self.page.locator("#status").inner_text())
        finally:
            self.page.context.set_offline(False)


if __name__ == "__main__":
    unittest.main()
