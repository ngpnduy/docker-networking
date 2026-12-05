"""Summarize actual results; preserve missing/failed measurements, never invent zeroes."""
import csv
import json
import math
import statistics
import sys
from pathlib import Path


def http_summary(path):
    with path.open() as handle:
        rows = list(csv.DictReader(handle))
    ok = [float(r["latency_ms"]) for r in rows if r["status"] == "200"]
    streak = longest = 0
    for row in rows:
        streak = 0 if row["status"] == "200" else streak + 1
        longest = max(longest, streak)
    ok.sort()
    return {"attempts": len(rows), "failures": len(rows) - len(ok),
            "success_pct": 100 * len(ok) / len(rows) if rows else None,
            "p50_ms": statistics.median(ok) if ok else None,
            "p95_ms": ok[math.ceil(0.95 * len(ok)) - 1] if ok else None,
            "longest_failure_streak_requests": longest}


def summarize(folder):
    out = {}
    for name in ["latency", "app-latency", "stability"]:
        p = folder / (name + ".csv")
        out[name] = http_summary(p) if p.exists() else {"error": "missing"}
    for name in ["tcp-forward", "tcp-reverse", "udp-10M", "udp-50M"]:
        try:
            data = json.loads((folder / (name + ".json")).read_text())
            if "error" in data:
                out[name] = {"error": data["error"]}
                continue
            end = data["end"]
            if name.startswith("tcp"):
                out[name] = {"receiver_mbps": end["sum_received"]["bits_per_second"] / 1e6}
            else:
                # iperf versions expose receiver statistics as sum_received or sum.
                result = end.get("sum_received") or end.get("sum")
                if not result or "lost_percent" not in result:
                    raise ValueError("UDP receiver loss unavailable; inspect raw JSON")
                out[name] = {"receiver_mbps": result["bits_per_second"] / 1e6,
                             "lost_percent": result["lost_percent"],
                             "jitter_ms": result.get("jitter_ms")}
        except (OSError, ValueError, KeyError) as exc:
            out[name] = {"error": str(exc)}
    return out


if __name__ == "__main__":
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2))
