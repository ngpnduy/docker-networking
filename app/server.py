"""Synthetic sensor data on B; distributed sensor analytics on A. Lab only."""
import json
import math
import os
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROLE = os.getenv("ROLE", "data")
PORT = int(os.getenv("PORT", "8000"))
DATA_URL = os.getenv("DATA_URL", "http://data:8000")
METHOD = os.getenv("METHOD", "direct")
BUCKETS = [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, math.inf]
lock = threading.Lock()
stats = {"requests": 0, "errors": 0, "bytes": 0, "seconds": 0.0,
         "buckets": [0] * len(BUCKETS)}


def record(elapsed, size, failed):
    with lock:
        stats["requests"] += 1
        stats["errors"] += int(failed)
        stats["bytes"] += size
        stats["seconds"] += elapsed
        for i, bound in enumerate(BUCKETS):
            stats["buckets"][i] += int(elapsed <= bound)


def metrics():
    labels = f'role="{ROLE}",method="{METHOD}"'
    with lock:
        lines = []
        for suffix, key in [("requests_total", "requests"), ("errors_total", "errors"),
                            ("response_bytes_total", "bytes")]:
            lines += [f"# TYPE lab_{suffix} counter", f"lab_{suffix}{{{labels}}} {stats[key]}"]
        lines.append("# TYPE lab_request_duration_seconds histogram")
        for bound, count in zip(BUCKETS, stats["buckets"]):
            le = "+Inf" if math.isinf(bound) else str(bound)
            lines.append(f'lab_request_duration_seconds_bucket{{{labels},le="{le}"}} {count}')
        lines += [f'lab_request_duration_seconds_sum{{{labels}}} {stats["seconds"]}',
                  f'lab_request_duration_seconds_count{{{labels}}} {stats["requests"]}']
    return ("\n".join(lines) + "\n").encode()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?", 1)[0]
        start = time.perf_counter()
        status = 200
        content_type = "application/json"
        measured = path in ("/readings", "/summary")
        try:
            if path == "/health":
                payload = {"status": "ok", "role": ROLE, "method": METHOD}
            elif path == "/metrics":
                self.respond(200, metrics(), "text/plain; version=0.0.4; charset=utf-8")
                return
            elif path == "/readings" and ROLE == "data":
                delay = Path(os.getenv("DELAY_FILE", "/tmp/delay-ms"))
                if delay.exists():
                    time.sleep(min(5000, max(0, int(delay.read_text()))) / 1000)
                payload = {"source": "synthetic-sensors", "readings": [
                    {"sensor": i, "temperature": round(22 + (i % 17) * 0.3, 2)}
                    for i in range(256)]}
            elif path == "/summary" and ROLE == "processor":
                with urllib.request.urlopen(DATA_URL + "/readings", timeout=3) as r:
                    data = json.load(r)
                values = [r["temperature"] for r in data["readings"]]
                payload = {"source": DATA_URL, "count": len(values),
                           "mean_temperature": sum(values) / len(values), "method": METHOD}
            else:
                status, payload = 404, {"error": "unknown endpoint"}
            body = json.dumps(payload).encode()
        except Exception as exc:
            status, body = 502, json.dumps({"error": str(exc)}).encode()
        if measured:
            record(time.perf_counter() - start, len(body), status >= 400)
        self.respond(status, body, content_type)

    def respond(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, fmt, *args):
        if self.path.split("?", 1)[0] not in ("/metrics", "/health"):
            print(json.dumps({"time": time.time(), "role": ROLE, "message": fmt % args}), flush=True)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
