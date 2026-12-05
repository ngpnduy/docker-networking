"""Local functional checks; these do not simulate cross-VM networking."""
import csv
import importlib.util
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class AppTests(unittest.TestCase):
    def test_distributed_flow_delay_metrics_failure_and_benchmark(self):
        with tempfile.TemporaryDirectory() as tmp:
            try:
                data_port, proc_port = port(), port()
            except PermissionError:
                self.skipTest("Environment forbids socket binding; run this integration check inside Ubuntu.")
            delay = Path(tmp) / "delay"
            procs = []
            try:
                for role, p in [("data", data_port), ("processor", proc_port)]:
                    env = {**os.environ, "ROLE": role, "PORT": str(p), "METHOD": "direct",
                           "DATA_URL": f"http://127.0.0.1:{data_port}", "DELAY_FILE": str(delay)}
                    proc = subprocess.Popen([sys.executable, str(ROOT / "app/server.py")], env=env,
                                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    procs.append(proc)
                    for _ in range(100):
                        try:
                            with urllib.request.urlopen(f"http://127.0.0.1:{p}/health", timeout=1) as r:
                                self.assertEqual(r.status, 200)
                            break
                        except OSError:
                            time.sleep(0.03)
                    else:
                        self.fail(f"{role} did not start")
                endpoint = f"http://127.0.0.1:{proc_port}"
                with urllib.request.urlopen(endpoint + "/summary") as r:
                    result = json.load(r)
                self.assertEqual(result["count"], 256)
                self.assertAlmostEqual(result["mean_temperature"], sum(22+(i%17)*.3 for i in range(256))/256)
                delay.write_text("150")
                before = time.monotonic()
                with urllib.request.urlopen(endpoint + "/summary") as r:
                    r.read()
                self.assertGreaterEqual(time.monotonic() - before, .14)
                delay.unlink()
                result = subprocess.check_output([sys.executable, str(ROOT / "app/bench.py"), endpoint + "/summary", "--count", "4", "--warmup", "0"], text=True)
                rows = list(csv.DictReader(io.StringIO(result)))
                self.assertEqual(len(rows), 4)
                self.assertTrue(all(row["status"] == "200" for row in rows))
                procs[0].terminate(); procs[0].wait(timeout=3)
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(endpoint + "/summary")
                self.assertEqual(ctx.exception.code, 502)
                with urllib.request.urlopen(endpoint + "/metrics") as r:
                    metrics = r.read().decode()
                self.assertIn('lab_errors_total{role="processor",method="direct"} 1', metrics)
                self.assertIn('lab_requests_total{role="processor",method="direct"} 7', metrics)
            finally:
                for proc in procs:
                    if proc.poll() is None:
                        proc.terminate()
                    proc.wait(timeout=3)

    def test_summary_preserves_failures_and_missing_measurements(self):
        spec = importlib.util.spec_from_file_location("summary", ROOT / "scripts/summarize.py")
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "latency.csv").write_text("status,latency_ms\n200,10\n0,3000\n200,20\n")
            result = mod.summarize(folder)
            self.assertEqual(result["latency"]["failures"], 1)
            self.assertEqual(result["latency"]["p95_ms"], 20)
            self.assertEqual(result["latency"]["p50_ms"], 15)
            self.assertIn("error", result["tcp-forward"])

    def test_handlers_and_metrics_in_memory(self):
        spec = importlib.util.spec_from_file_location("server", ROOT / "app/server.py")
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        def call(path):
            handler = object.__new__(mod.Handler)
            handler.path = path
            result = {}
            def respond(status, body, content_type):
                result.update(status=status, body=body)
            handler.respond = respond
            handler.do_GET()
            return result
        mod.ROLE = "data"
        data = call("/readings")
        self.assertEqual(data["status"], 200)
        self.assertEqual(len(json.loads(data["body"])["readings"]), 256)
        with tempfile.TemporaryDirectory() as tmp:
            delay = Path(tmp) / "delay"
            delay.write_text("50")
            with patch.dict(os.environ, {"DELAY_FILE": str(delay)}), patch.object(mod.time, "sleep") as sleep:
                call("/readings")
                sleep.assert_called_once_with(.05)
        mod.ROLE = "processor"
        with patch.object(mod.urllib.request, "urlopen", return_value=io.BytesIO(data["body"])):
            result = call("/summary")
        self.assertEqual(json.loads(result["body"])["count"], 256)
        with patch.object(mod.urllib.request, "urlopen", side_effect=OSError("upstream unavailable")):
            self.assertEqual(call("/summary")["status"], 502)
        count = mod.stats["requests"]
        call("/health"); metrics = call("/metrics")
        self.assertEqual(mod.stats["requests"], count)
        self.assertIn(b'lab_errors_total{role="processor",method="direct"} 1', metrics["body"])


if __name__ == "__main__":
    unittest.main()
