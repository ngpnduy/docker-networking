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


class CompareModesTests(unittest.TestCase):
    """Synthetic fixture values below only exercise the parser; they are not lab results."""

    def load(self):
        spec = importlib.util.spec_from_file_location("compare", ROOT / "scripts/compare-modes.py")
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        return mod

    def make_run(self, root, method, repeat, p50, tcp, udp_error=False):
        folder = root / f"{method}-{repeat}-20260101T000000Z"
        folder.mkdir()
        (folder / "metadata.txt").write_text(f"method={method}\nrepeat={repeat}\nutc=2026-01-01T00:00:00Z\n")
        (folder / "iperf-version.txt").write_text("iperf 3.12 (cJSON 1.7.15)\n")
        udp = {"error": "unable to connect"} if udp_error else {"receiver_mbps": 9.99, "lost_percent": 0.1, "jitter_ms": 0.2}
        (folder / "summary.json").write_text(json.dumps({
            "latency": {"p50_ms": p50, "p95_ms": p50 * 2, "attempts": 100, "failures": 0, "success_pct": 100.0},
            "app-latency": {"p50_ms": p50 + 1, "p95_ms": p50 + 3},
            "tcp-forward": {"receiver_mbps": tcp}, "tcp-reverse": {"receiver_mbps": tcp - 10},
            "udp-10M": udp, "udp-50M": {"receiver_mbps": 30.0, "lost_percent": 2.0, "jitter_ms": 0.5},
            "stability": {"attempts": 120, "failures": 1, "success_pct": 99.17,
                          "longest_failure_streak_requests": 1, "p95_ms": p50 * 3}}))

    def make_resources(self, root, node, method, repeat, phase, cpu):
        folder = root / f"resources-{node}-{method}-{repeat}-{phase}-20260101T000000Z"
        folder.mkdir()
        lines = ["--procs-- ---memory--- ---cpu---", " r b swpd free us sy id wa st",
                 " 1 0 0 1000 50 50 0 0 0"] + [f" 1 0 0 1000 {cpu} 0 {100 - cpu} 0 0"] * 3
        (folder / "vmstat.txt").write_text("\n".join(lines) + "\n")
        name = "dn-a-processor-1" if node == "a" else "dn-b-data-1"
        (folder / "docker-stats.jsonl").write_text(
            "2026-01-01T00:00:00Z\n" + json.dumps({"Name": name, "CPUPerc": "12.5%", "MemUsage": "64MiB / 256MiB"}) + "\n")

    def test_tables_deltas_and_warnings(self):
        mod = self.load()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i, (p50, tcp) in enumerate([(2.0, 1000.0), (2.2, 1100.0), (2.4, 900.0)], 1):
                self.make_run(root, "direct", f"r{i}", p50, tcp)
                for node in "ab":
                    self.make_resources(root, node, "direct", f"r{i}", "idle", 10)
                    self.make_resources(root, node, "direct", f"r{i}", "busy", 30)
            self.make_run(root, "overlay", "r1", 4.0, 500.0, udp_error=True)
            out = io.StringIO()
            warnings = []
            runs = mod.load_runs(root, warnings)
            mod.attach_resources(runs, mod.load_resources(root), warnings)
            mod.sanity_checks(runs, warnings)
            mod.print_report(runs, warnings, out)
            text = out.getvalue()
            self.assertIn("| Port mapping (3) | 2.20 ± 0.20 / 4.40 ± 0.40 | 1000.0 ± 100.0 / 990.0 ± 100.0 |", text)
            self.assertIn("20.0 ± 0.0 / 20.0 ± 0.0 |", text)          # busy − idle VM CPU, first vmstat line skipped
            self.assertIn("12.5 ± 0.0 / 64.0 ± 0.0", text)            # processor CPU / MiB
            self.assertIn("| Overlay (VXLAN) | +81.8% |", text)       # (4.0 − 2.2) / 2.2
            self.assertIn("N/A [0/1]", text)                           # failed UDP stays N/A, not 0
            self.assertIn("overlay-r1-20260101T000000Z: udp-10M has no valid result", text)
            self.assertIn("encrypted: 0 run(s) found", text)
            self.assertIn("UDP 50M receiver only 30.00", text)
            self.assertIn("missing resources-a-overlay-r1-idle", text)
            csv_path = root / "per-run.csv"
            mod.write_csv(runs, csv_path)
            with csv_path.open(encoding="utf-8") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 4)
            report = root / "report.md"
            mod.main([str(root), "-o", str(report)])
            self.assertIn("Table A", report.read_text(encoding="utf-8"))

    def test_duplicate_run_is_rejected(self):
        mod = self.load()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_run(root, "overlay", "r1", 3.0, 800.0)
            dup = root / "overlay-r1-20260101T010000Z"
            dup.mkdir()
            for name in ["metadata.txt", "summary.json"]:
                (dup / name).write_text((root / "overlay-r1-20260101T000000Z" / name).read_text())
            with self.assertRaises(SystemExit):
                mod.load_runs(root, [])


if __name__ == "__main__":
    unittest.main()
