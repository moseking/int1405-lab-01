"""Capture example interactions separately from the timed benchmark."""
import argparse
import json
from pathlib import Path

from lab.browser import CASES, LAB, browser_lab, submit


def capture(output):
    output.mkdir(exist_ok=True, parents=True)
    with browser_lab() as (page, url, arrivals):
        trace = []
        for name, mode, case, status in [
            ("form", "traditional", "valid", 200),
            ("client", "local", "email", None),
            ("server", "traditional", "email", 422)
        ]:
            page.locator("#reset").click()
            initial = arrivals.total
            row = submit(page, mode, CASES[case][0], 300)
            received = arrivals.total - initial
            if ("failure" in row or row["status"] != status or
                    received != int(status is not None) or row["blocked"] != 1 - received):
                raise RuntimeError(row)
            trace.append({"image": name, "arrived": received, **row})
            page.locator("main").screenshot(path=output / (name + ".png"))
            if name == "client":
                # Legible excerpt for the report: fields through email + result + counters.
                box = page.locator(".panels").bounding_box()
                bottom = page.locator("#email-error").bounding_box()
                box["height"] = bottom["y"] + bottom["height"] - box["y"]
                page.screenshot(path=output / "client-detail.png", clip=box)

        page.goto(url + "/assets/probe.html")
        with page.expect_response(url + "/api/register") as info:
            page.locator("#probe").click()
        page.locator("#code").filter(has_text="HTTP 422").wait_for()
        response = info.value.json()
        shown = json.loads(page.locator("#raw").inner_text())
        if shown != response or info.value.status != 422 or list(response["errors"]) != ["email"]:
            raise RuntimeError("The API evidence does not match the response.")
        page.locator("article").screenshot(path=output / "direct-api.png")
        trace.append({"image": "direct-api", "status": info.value.status, "body": response})
        (output / "trace.json").write_text(json.dumps(trace, indent=2, ensure_ascii=False),
                                           encoding="utf-8")
        print("Captured form, local rejection, server rejection and direct API response.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=LAB / "screenshots" / "latest")
    capture(parser.parse_args().out)
