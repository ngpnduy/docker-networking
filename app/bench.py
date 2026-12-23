"""HTTP transaction latency. This is NOT ICMP RTT or network packet loss."""
import argparse
import csv
import datetime
import json
import sys
import time
import urllib.request


def request(url):
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=3) as r:
            body = r.read()
            json.loads(body)
            return (time.perf_counter() - start) * 1000, r.status, len(body), ""
    except Exception as exc:
        return (time.perf_counter() - start) * 1000, 0, 0, str(exc)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("url")
    p.add_argument("--count", type=int, default=100)
    p.add_argument("--duration", type=float, default=0)
    p.add_argument("--interval", type=float, default=0)
    p.add_argument("--warmup", type=int, default=10)
    a = p.parse_args()
    for _ in range(a.warmup):
        request(a.url)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["utc", "elapsed_s", "latency_ms", "status", "bytes", "error"])
    start = time.monotonic()
    i = 0
    while (time.monotonic() - start < a.duration) if a.duration else (i < a.count):
        tick = time.monotonic()
        latency, status, size, err = request(a.url)
        writer.writerow([datetime.datetime.now(datetime.timezone.utc).isoformat(),
                         round(tick - start, 3), round(latency, 3), status, size, err])
        sys.stdout.flush()
        i += 1
        time.sleep(max(0, a.interval - (time.monotonic() - tick)))


if __name__ == "__main__":
    main()
