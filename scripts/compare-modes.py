"""Task 3 comparison for Person 2: direct vs overlay vs encrypted overlay.

Reads only real measurements already written by benchmark.sh and resources.sh:

    results/<method>-<repeat>-<UTC>/summary.json (+ metadata.txt, iperf-version.txt)
    results/resources-<a|b>-<method>-<repeat>-<idle|busy>-<UTC>/{vmstat.txt,docker-stats.jsonl}

Prints Markdown tables ready to paste into the report and, optionally, a per-run
CSV for charts. Missing values stay N/A; nothing is filled with zero.

    python3 scripts/compare-modes.py results > results/task3-comparison.md
    python3 scripts/compare-modes.py results --csv results/task3-per-run.csv
    py scripts/compare-modes.py results -o results/task3-comparison.md   (Windows)
"""
import argparse
import csv
import importlib.util
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

MODES = ["direct", "overlay", "encrypted"]
LABEL = {"direct": "Port mapping", "overlay": "Overlay (VXLAN)", "encrypted": "Encrypted overlay (IPsec)"}
OFFERED_UDP = {"udp-10M": 10.0, "udp-50M": 50.0}
RESOURCE_DIR = re.compile(r"^resources-(a|b)-(direct|overlay|encrypted)-(.+)-(idle|busy)-(\d{8}T\d{6}Z)$")
SERVICES = ["processor", "data", "iperf"]

# Per-run fields: (column name, summary section, field)
RUN_FIELDS = [
    ("http_p50_ms", "latency", "p50_ms"),
    ("http_p95_ms", "latency", "p95_ms"),
    ("app_p50_ms", "app-latency", "p50_ms"),
    ("app_p95_ms", "app-latency", "p95_ms"),
    ("tcp_a_to_b_mbps", "tcp-forward", "receiver_mbps"),
    ("tcp_b_to_a_mbps", "tcp-reverse", "receiver_mbps"),
    ("udp10_loss_pct", "udp-10M", "lost_percent"),
    ("udp50_loss_pct", "udp-50M", "lost_percent"),
    ("udp10_jitter_ms", "udp-10M", "jitter_ms"),
    ("udp50_jitter_ms", "udp-50M", "jitter_ms"),
    ("udp10_rx_mbps", "udp-10M", "receiver_mbps"),
    ("udp50_rx_mbps", "udp-50M", "receiver_mbps"),
    ("stability_success_pct", "stability", "success_pct"),
    ("stability_attempts", "stability", "attempts"),
    ("stability_failures", "stability", "failures"),
    ("stability_longest_streak", "stability", "longest_failure_streak_requests"),
    ("stability_p95_ms", "stability", "p95_ms"),
]


def load_memory_parser():
    spec = importlib.util.spec_from_file_location("report_results", Path(__file__).with_name("report-results.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.memory_mib


memory_mib = load_memory_parser()


def mean_sd(values):
    values = [v for v in values if isinstance(v, (int, float))]
    if not values:
        return None, None, 0
    return statistics.mean(values), (statistics.stdev(values) if len(values) > 1 else None), len(values)


def fmt(values, digits=2, expected=None):
    avg, sd, n = mean_sd(values)
    if avg is None:
        return "N/A" + (f" [0/{expected}]" if expected else "")
    text = f"{avg:.{digits}f}" + (f" ± {sd:.{digits}f}" if sd is not None else " (n=1)")
    if expected is not None and n != expected:
        text += f" [{n}/{expected}]"
    return text


def read_meta(folder):
    meta = {}
    path = folder / "metadata.txt"
    if path.exists():
        for line in path.read_text().splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                meta[k.strip()] = v.strip()
    return meta


def load_runs(root, warnings):
    runs = defaultdict(list)
    seen = {}
    for path in sorted(root.glob("*/summary.json")):
        folder = path.parent
        meta = read_meta(folder)
        method, repeat = meta.get("method"), meta.get("repeat")
        if method not in MODES or not repeat:
            warnings.append(f"{folder.name}: metadata.txt lacks a valid method/repeat; skipped.")
            continue
        if (method, repeat) in seen:
            raise SystemExit(f"Duplicate run {method} {repeat}: {seen[(method, repeat)]} and {folder.name}. "
                             "Move the superseded folder outside the input directory (do not delete it), then rerun.")
        seen[(method, repeat)] = folder.name
        data = json.loads(path.read_text())
        row = {"method": method, "repeat": repeat, "folder": folder.name, "utc": meta.get("utc", "")}
        for column, section, field in RUN_FIELDS:
            value = data.get(section, {}).get(field)
            row[column] = value if isinstance(value, (int, float)) else None
        for section, part in data.items():
            if isinstance(part, dict) and "error" in part:
                warnings.append(f"{folder.name}: {section} has no valid result ({part['error']}).")
        version = folder / "iperf-version.txt"
        row["iperf"] = version.read_text().splitlines()[0].strip() if version.exists() and version.read_text().strip() else ""
        runs[method].append(row)
    return runs


def vm_cpu(folder):
    header, samples = None, []
    path = folder / "vmstat.txt"
    if not path.exists():
        return None
    for line in path.read_text().splitlines():
        parts = line.split()
        if {"us", "sy", "id"} <= set(parts):
            header = parts
        elif header and len(parts) == len(header) and all(p.lstrip("-").isdigit() for p in parts):
            row = dict(zip(header, map(int, parts)))
            samples.append(row["us"] + row["sy"])
    samples = samples[1:]  # first vmstat line is the average since boot
    return statistics.mean(samples) if samples else None


def container_usage(folder):
    usage = defaultdict(lambda: {"cpu": [], "mem": []})
    path = folder / "docker-stats.jsonl"
    if not path.exists():
        return {}
    for line in path.read_text().splitlines():
        if not line.startswith("{"):
            continue
        row = json.loads(line)
        service = next((s for s in SERVICES if f"-{s}-" in row.get("Name", "") or row.get("Name", "").endswith(f"-{s}")), None)
        if not service:
            continue
        usage[service]["cpu"].append(float(row["CPUPerc"].rstrip("%")))
        mem = memory_mib(row["MemUsage"].split("/")[0])
        if mem is not None:
            usage[service]["mem"].append(mem)
    return {s: {"cpu": statistics.mean(v["cpu"]) if v["cpu"] else None,
                "mem": statistics.mean(v["mem"]) if v["mem"] else None} for s, v in usage.items()}


def load_resources(root):
    windows, duplicates = {}, []
    for folder in sorted(root.glob("resources-*")):
        match = RESOURCE_DIR.match(folder.name)
        if not match:
            continue
        node, method, repeat, phase, _ = match.groups()
        key = (node, method, repeat, phase)
        if key in windows:
            duplicates.append(f"{windows[key]['folder']} and {folder.name}")
        windows[key] = {"folder": folder.name, "vm_cpu": vm_cpu(folder), "containers": container_usage(folder)}
    if duplicates:
        raise SystemExit("Duplicate resource windows: " + "; ".join(duplicates) +
                         ". Archive the superseded folders outside the input directory, then rerun.")
    return windows


def attach_resources(runs, windows, warnings):
    for method, rows in runs.items():
        for row in rows:
            for node in "ab":
                idle = windows.get((node, method, row["repeat"], "idle"))
                busy = windows.get((node, method, row["repeat"], "busy"))
                for phase, win in (("idle", idle), ("busy", busy)):
                    row[f"{node}_vm_cpu_{phase}"] = win["vm_cpu"] if win else None
                    if not win:
                        warnings.append(f"{method} {row['repeat']}: missing resources-{node}-{method}-{row['repeat']}-{phase}-*.")
                row[f"{node}_vm_cpu_delta"] = (row[f"{node}_vm_cpu_busy"] - row[f"{node}_vm_cpu_idle"]
                                               if row[f"{node}_vm_cpu_busy"] is not None and row[f"{node}_vm_cpu_idle"] is not None else None)
                containers = busy["containers"] if busy else {}
                for service in SERVICES:
                    usage = containers.get(service, {})
                    row[f"{node}_{service}_cpu"] = usage.get("cpu")
                    row[f"{node}_{service}_mem"] = usage.get("mem")


def sanity_checks(runs, warnings):
    for method in MODES:
        n = len(runs.get(method, []))
        if n < 3:
            warnings.append(f"{method}: {n} run(s) found; the protocol requires 3 before submission.")
    versions = {row["iperf"] for rows in runs.values() for row in rows if row["iperf"]}
    if len(versions) > 1:
        warnings.append("Different iperf versions across runs: " + "; ".join(sorted(versions)))
    for rows in runs.values():
        for row in rows:
            for offered in OFFERED_UDP.values():
                rx = row[f"udp{int(offered)}_rx_mbps"]
                if rx is not None and rx < 0.9 * offered:
                    warnings.append(f"{row['folder']}: UDP {int(offered)}M receiver only {rx:.2f} Mbit/s; check sender limits/CPU "
                                    "before comparing loss at this offered rate.")
            attempts = row["stability_attempts"]
            if attempts is not None and attempts < 110:
                warnings.append(f"{row['folder']}: stability window has {attempts} attempts (<110 expected for 120 s at 1 s); "
                                "timeouts lowered the request rate.")


def relative(base_rows, rows, column):
    base, base_sd, _ = mean_sd([r[column] for r in base_rows])
    value, value_sd, _ = mean_sd([r[column] for r in rows])
    if base is None or value is None or base == 0:
        return "N/A"
    text = f"{100 * (value - base) / base:+.1f}%"
    if base_sd is not None and value_sd is not None and abs(value - base) <= base_sd + value_sd:
        text += " ≈"
    return text


def col(rows, name):
    return [r[name] for r in rows]


def print_report(runs, warnings, out):
    w = out.write
    w("# Task 3 — measured comparison of communication configurations\n\n")
    w("Generated by `scripts/compare-modes.py` from raw benchmark and resource folders. "
      "Cells show mean ± sample SD across runs; `[k/n]` means only k of n runs have a valid value; N/A means not measured. "
      "p95 columns are the mean of per-run p95 values, not a pooled p95.\n\n")

    w("## Run inventory\n\n| Configuration | Runs (repeat → folder) |\n|---|---|\n")
    for m in MODES:
        rows = runs.get(m, [])
        w(f"| {LABEL[m]} | " + ("; ".join(f"{r['repeat']} → `{r['folder']}`" for r in rows) or "none") + " |\n")

    w("\n## Table A — main comparison (five metric groups)\n\n")
    w("| Configuration (runs) | HTTP latency p50 / p95 (ms) | TCP throughput A→B / B→A (Mbit/s) | "
      "UDP loss at 10 / 50 Mbit/s (%) | Stability: success (%) / worst failure streak (requests) | "
      "Resource overhead: VM CPU busy − idle, A / B (percentage points) |\n|---|---|---|---|---|---|\n")
    for m in MODES:
        rows = runs.get(m, [])
        n = len(rows)
        streaks = [r["stability_longest_streak"] for r in rows if r["stability_longest_streak"] is not None]
        w(f"| {LABEL[m]} ({n}) | {fmt(col(rows, 'http_p50_ms'), 2, n)} / {fmt(col(rows, 'http_p95_ms'), 2, n)} | "
          f"{fmt(col(rows, 'tcp_a_to_b_mbps'), 1, n)} / {fmt(col(rows, 'tcp_b_to_a_mbps'), 1, n)} | "
          f"{fmt(col(rows, 'udp10_loss_pct'), 3, n)} / {fmt(col(rows, 'udp50_loss_pct'), 3, n)} | "
          f"{fmt(col(rows, 'stability_success_pct'), 2, n)} / {max(streaks) if streaks else 'N/A'} | "
          f"{fmt(col(rows, 'a_vm_cpu_delta'), 1, n)} / {fmt(col(rows, 'b_vm_cpu_delta'), 1, n)} |\n")
    w("\nHTTP latency: 100 sequential GET `/readings` from the processor container on A to the data service on B, "
      "new TCP connection per request. TCP: iperf3, 1 stream, 20 s after 2 s omitted, receiver goodput. "
      "UDP: iperf3, 1200-byte datagrams, receiver-side loss. Stability: GET every 1 s for 120 s, 3 s timeout. "
      "Resource: mean VM CPU (vmstat us+sy) during the benchmark minus the idle window of the same run.\n")

    w("\n## Table B — supplementary measurements\n\n")
    w("| Configuration | App `/summary` p50 / p95 (ms) | UDP jitter 10 / 50 (ms) | UDP received 10 / 50 (Mbit/s) | "
      "Stability p95 (ms) | Attempts / failures (all runs) |\n|---|---|---|---|---|---|\n")
    for m in MODES:
        rows = runs.get(m, [])
        n = len(rows)
        attempts = sum(r["stability_attempts"] or 0 for r in rows)
        failures = sum(r["stability_failures"] or 0 for r in rows)
        w(f"| {LABEL[m]} | {fmt(col(rows, 'app_p50_ms'), 2, n)} / {fmt(col(rows, 'app_p95_ms'), 2, n)} | "
          f"{fmt(col(rows, 'udp10_jitter_ms'), 3, n)} / {fmt(col(rows, 'udp50_jitter_ms'), 3, n)} | "
          f"{fmt(col(rows, 'udp10_rx_mbps'), 2, n)} / {fmt(col(rows, 'udp50_rx_mbps'), 2, n)} | "
          f"{fmt(col(rows, 'stability_p95_ms'), 2, n)} | {attempts if rows else 'N/A'} / {failures if rows else 'N/A'} |\n")

    w("\n## Table C — resources per node (benchmark window unless stated)\n\n")
    w("| Configuration | A VM CPU idle / busy (%) | B VM CPU idle / busy (%) | A processor CPU (%) / RAM (MiB) | "
      "B data CPU (%) / RAM (MiB) | B iperf CPU (%) / RAM (MiB) |\n|---|---|---|---|---|---|\n")
    for m in MODES:
        rows = runs.get(m, [])
        n = len(rows)
        w(f"| {LABEL[m]} | {fmt(col(rows, 'a_vm_cpu_idle'), 1, n)} / {fmt(col(rows, 'a_vm_cpu_busy'), 1, n)} | "
          f"{fmt(col(rows, 'b_vm_cpu_idle'), 1, n)} / {fmt(col(rows, 'b_vm_cpu_busy'), 1, n)} | "
          f"{fmt(col(rows, 'a_processor_cpu'), 1, n)} / {fmt(col(rows, 'a_processor_mem'), 1, n)} | "
          f"{fmt(col(rows, 'b_data_cpu'), 1, n)} / {fmt(col(rows, 'b_data_mem'), 1, n)} | "
          f"{fmt(col(rows, 'b_iperf_cpu'), 1, n)} / {fmt(col(rows, 'b_iperf_mem'), 1, n)} |\n")
    w("\nVM CPU is a share of the whole VM (vmstat); container CPU uses 100% = one core (docker stats). "
      "The two scales are not added or subtracted. Busy windows mix HTTP, iperf TCP/UDP and stability phases, "
      "so the values are workload averages, not the pure cost of the network path. Kernel VXLAN/IPsec work "
      "is mostly visible in VM CPU, not in container CPU.\n")

    w("\n## Table D — change relative to port mapping\n\n")
    w("| Configuration | HTTP p50 | HTTP p95 | TCP A→B | TCP B→A | A VM CPU Δ | B VM CPU Δ |\n|---|---|---|---|---|---|---|\n")
    base = runs.get("direct", [])
    for m in ["overlay", "encrypted"]:
        rows = runs.get(m, [])
        cells = [relative(base, rows, c) for c in
                 ["http_p50_ms", "http_p95_ms", "tcp_a_to_b_mbps", "tcp_b_to_a_mbps", "a_vm_cpu_delta", "b_vm_cpu_delta"]]
        w(f"| {LABEL[m]} | " + " | ".join(cells) + " |\n")
    w("\n`≈` marks a difference no larger than the sum of the two run-to-run SDs (the mean ± SD ranges overlap). "
      "With three runs per configuration this is a screening rule, not a statistical significance test: "
      "describe such differences as not clearly distinguishable in this setup.\n")

    w("\n## Appendix — per-run values\n\n")
    w("| Run folder | p50 / p95 ms | TCP A→B / B→A Mbit/s | UDP loss 10 / 50 % | Success % (streak) | VM CPU Δ A / B |\n"
      "|---|---|---|---|---|---|\n")

    def v(x, d):
        return "N/A" if x is None else f"{x:.{d}f}"

    for m in MODES:
        for r in runs.get(m, []):
            w(f"| `{r['folder']}` | {v(r['http_p50_ms'], 2)} / {v(r['http_p95_ms'], 2)} | "
              f"{v(r['tcp_a_to_b_mbps'], 1)} / {v(r['tcp_b_to_a_mbps'], 1)} | "
              f"{v(r['udp10_loss_pct'], 3)} / {v(r['udp50_loss_pct'], 3)} | "
              f"{v(r['stability_success_pct'], 2)} ({r['stability_longest_streak'] if r['stability_longest_streak'] is not None else 'N/A'}) | "
              f"{v(r.get('a_vm_cpu_delta'), 1)} / {v(r.get('b_vm_cpu_delta'), 1)} |\n")

    w("\n## Checks before using these numbers\n\n")
    if warnings:
        for item in dict.fromkeys(warnings):
            w(f"- {item}\n")
    else:
        w("- No automatic warnings. Still confirm the session log: same host conditions, monitoring stopped, no scan running.\n")


def write_csv(runs, path):
    rows = [r for m in MODES for r in runs.get(m, [])]
    if not rows:
        return
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in keys})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("root", nargs="?", default="results", type=Path)
    parser.add_argument("--csv", type=Path, help="also write one row per run, for charts")
    parser.add_argument("-o", "--output", type=Path, help="write the Markdown report to this UTF-8 file instead of stdout")
    args = parser.parse_args(argv)
    warnings = []
    runs = load_runs(args.root, warnings)
    attach_resources(runs, load_resources(args.root), warnings)
    sanity_checks(runs, warnings)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            print_report(runs, warnings, handle)
    else:
        # Windows consoles default to cp1252, which cannot encode ±, ≈ or →.
        sys.stdout.reconfigure(encoding="utf-8")
        print_report(runs, warnings, sys.stdout)
    if args.csv:
        write_csv(runs, args.csv)


if __name__ == "__main__":
    main()
