"""Summarise k6 raw JSON runs: p95 (ms), requests/s, unexpected-failure % for the
measured phase of the 'lend' operation. Usage: python summarise.py results/raw_*.json"""
import json
import sys

P95_LIMIT_MS = 500
FAIL_LIMIT_PCT = 1.0
MEASURE_S = 60


def percentile(values, p):
    v = sorted(values)
    k = (len(v) - 1) * p / 100
    f = int(k)
    c = min(f + 1, len(v) - 1)
    return v[f] + (v[c] - v[f]) * (k - f)


def summarise(path):
    durations, failed = [], []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            row = json.loads(line)
            if row.get("type") != "Point":
                continue
            tags = row["data"].get("tags", {})
            if tags.get("phase") != "measured" or tags.get("name") != "lend":
                continue
            if row["metric"] == "http_req_duration":
                durations.append(row["data"]["value"])
            elif row["metric"] == "http_req_failed":
                failed.append(row["data"]["value"])
    n = len(durations)
    p95 = percentile(durations, 95)
    rps = n / MEASURE_S
    fail_pct = 100 * sum(failed) / len(failed) if failed else float("nan")
    ok = p95 <= P95_LIMIT_MS and fail_pct < FAIL_LIMIT_PCT
    print(f"{path}: n={n} p95={p95:.1f} ms  req/s={rps:.2f}  "
          f"failed={fail_pct:.2f}%  -> {'PASS' if ok else 'FAIL'}")


for p in sys.argv[1:]:
    summarise(p)
