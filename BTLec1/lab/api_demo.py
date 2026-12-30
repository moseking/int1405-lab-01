"""Trace browser submissions and independent HTTP requests without logging secrets."""
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from lab.browser import browser_lab, submit, CASES, VALID


def run():
    with browser_lab() as (page, base, arrivals):
        print("Loopback", base, "POST /api/register, simulated wait = 100 ms")
        for mode, case, expected in (("traditional", "email", 422), ("local", "email", None),
                                     ("local", "username", None), ("local", "mismatch", None),
                                     ("local", "valid", 200)):
            start = arrivals.total
            row = submit(page, mode, CASES[case][0])
            delta = arrivals.total - start
            print(f"{mode} {case}: POSTs={delta} blocked={row['blocked']} HTTP={row['status']}")
            if (row["status"], delta, row["blocked"]) != (expected, int(expected is not None), int(expected is None)):
                raise RuntimeError("Browser and server disagree")
        for fields, status in (({"client_valid": True}, 422), (dict(VALID, email="bad", client_valid=True), 422),
                               (dict(VALID, delay_ms=False), 400)):
            request = Request(base + "/api/register", data=json.dumps({"delay_ms": 100, **fields}).encode(),
                              headers={"Content-Type":"application/json"})
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as exc:
                response = exc
            with response:
                result = json.load(response)
                print(f"Direct POST /api/register HTTP={response.status} errors={sorted(result['errors'])}")
                if response.status != status or result["ok"]:
                    raise RuntimeError("Server accepted invalid input")


if __name__ == "__main__":
    run()
