"""Measure real form submissions. Run from BTLec1 with python -m lab.benchmark."""
import argparse
import csv
import json
import os
import platform
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from statistics import fmean

from lab.backend.server import DELAYS
from lab.browser import CASES, LAB, browser_lab, submit

MODES = ("traditional", "local")


def ensure(condition, detail):
    if not condition:
        raise RuntimeError(f"Measurement failed: {detail}")


def mean(rows, field):
    values = [row[field] for row in rows if row[field] is not None]
    return fmean(values) if values else None


def summarize(rows):
    invalid = [r for r in rows if r["case"] != "valid"]
    valid = [r for r in rows if r["case"] == "valid"]
    return {
        "attempts": len(rows),
        **{k: sum(r[k] for r in rows) for k in ("sent", "blocked", "arrived", "browser_posts")},
        "invalid_sent": sum(r["sent"] for r in invalid),
        "feedback_ms": mean(rows, "feedback_ms"),
        "invalid_feedback_ms": mean(invalid, "feedback_ms"),
        "valid_feedback_ms": mean(valid, "feedback_ms"),
        "http_ms": mean(rows, "http_ms"),
        "invalid_http_ms": mean(invalid, "http_ms"),
        "processing_ms": mean(rows, "processing_ms")
    }


def compare(rows):
    result = {mode: summarize([r for r in rows if r["mode"] == mode]) for mode in MODES}
    a, b = (result[m] for m in MODES)
    result["difference"] = {
        "unnecessary_posts_avoided": a["invalid_sent"] - b["invalid_sent"],
        "feedback_ms": a["feedback_ms"] - b["feedback_ms"],
        "invalid_feedback_ms": a["invalid_feedback_ms"] - b["invalid_feedback_ms"]
    }
    return result


def run_one(page, arrivals, posts, case, delay, mode, repeat):
    data, errors = CASES[case]
    previous, count = arrivals.total, len(posts)
    row = submit(page, mode, data, delay)
    row.update(case=case, repeat=repeat, arrived=arrivals.total - previous,
               browser_posts=len(posts) - count)
    sent = int(not errors or mode == "traditional")
    expected_status = (422 if errors else 200) if sent else None
    ensure("failure" not in row and row["status"] == expected_status, row)
    ensure(row["mode"] == mode and row["delay_ms"] == delay, row)
    ensure(row["sent"] == row["arrived"] == row["browser_posts"] == sent, row)
    ensure(row["blocked"] == 1 - sent and set(row["error_fields"]) == errors, row)
    for key in ("sent_at", "received_at", "http_ms", "processing_ms", "arrival_id"):
        ensure((row[key] is not None) == bool(sent), row)
    if sent:
        ensure(row["arrival_id"] == previous + 1, row)
    row["error_fields"] = "|".join(sorted(errors))
    return row


def csv_write(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def chart(page, by_delay, output):
    """Render an offline, zero-based bar chart using only observed feedback times."""
    high = max(values[mode]["feedback_ms"] for values in by_delay.values() for mode in MODES)
    bands = []
    for delay, values in by_delay.items():
        lines = []
        for mode in MODES:
            ms = values[mode]["feedback_ms"]
            label = "Traditional Network" if mode == "traditional" else "Latency Hiding"
            lines.append(f'<div class="row"><span>{label}</span><div><i class="{mode}" '
                         f'style="width:{ms/high*100:.4f}%"></i><b>{ms:.2f}</b></div></div>')
        bands.append(f'<section><strong>{delay} ms</strong><article>{"".join(lines)}</article></section>')
    page.set_content("""<!doctype html><html lang="vi"><meta charset="utf-8">
        <style>
        body{margin:0;font:20px "Segoe UI",sans-serif;color:#193950}
        main{width:900px;margin:0;padding:8px 14px}
        section{display:flex;align-items:center;padding:7px 0}
        section+section{border-top:1px solid #ccd6dd}
        strong{width:94px}article{flex:1}.row{display:flex;align-items:center;height:32px}
        span{width:202px} .row div{flex:1;position:relative;display:flex;align-items:center;
          border-left:1px solid #516274;margin-right:90px}
        i{height:18px;background:#203e5c;flex-shrink:0} i.local{background:#09786e}
        b{padding-left:8px;font-variant-numeric:tabular-nums}
        </style><main>""" + "".join(bands) + "</main></html>")
    page.locator("main").screenshot(path=output / "feedback.png")


def benchmark(repeats, output):
    rows = []
    posts = []
    with browser_lab() as (page, url, arrivals):
        info = {
            "start_utc": datetime.now(timezone.utc).isoformat(),
            "platform": platform.platform(), "machine": platform.machine(),
            "python": platform.python_version(), "flask": version("flask"),
            "playwright": version("playwright"), "channel": os.getenv("LAB_BROWSER", "chrome"),
            "browser_version": page.context.browser.version,
            "repeats_per_case_mode_delay": repeats,
            "simulated_delay_ms": DELAYS, "host": "127.0.0.1", "serial": True,
        }
        page.on("request", lambda r: posts.append(r.url) if r.method == "POST" else None)
        for delay in DELAYS:
            for repeat in range(1, repeats + 1):
                for index, case in enumerate(CASES):
                    # Keep paired inputs adjacent and vary which mode goes first.
                    order = MODES if (repeat + index) % 2 else MODES[::-1]
                    for mode in order:
                        rows.append(run_one(page, arrivals, posts, case, delay, mode, repeat))
            print(f"{delay} ms: {len(rows)} attempts so far, {arrivals.total} received", flush=True)

        ensure(all(p == url + "/api/register" for p in posts), "unexpected URL")
        ensure(len(rows) == repeats * len(DELAYS) * len(CASES) * 2, "missing attempts")
        for name, expected in {"sent": len(posts), "received": arrivals.total,
                               "attempts": len(rows), "blocked": len(rows) - len(posts)}.items():
            ensure(int(page.locator("#" + name).inner_text()) == expected, name)
        info["finish_utc"] = datetime.now(timezone.utc).isoformat()
        summary = {
            "environment": info, "overall": compare(rows),
            "by_delay": {str(d): compare([r for r in rows if r["delay_ms"] == d]) for d in DELAYS},
            "by_case": {c: {m: summarize([r for r in rows if r["case"] == c and r["mode"] == m])
                             for m in MODES} for c in CASES}
        }
        table = [{"delay_ms": d, "mode": m, **v[m]}
                 for d, v in summary["by_delay"].items() for m in MODES]
        output.mkdir(parents=True, exist_ok=True)
        csv_write(output / "attempts.csv", rows)
        csv_write(output / "comparison.csv", table)
        (output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        chart(page, summary["by_delay"], output)
        print(json.dumps(summary["overall"], indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--out", type=Path, default=LAB / "results" / "latest")
    args = parser.parse_args()
    if args.repeats < 2:
        parser.error("Use at least two repeats.")
    benchmark(args.repeats, args.out)
