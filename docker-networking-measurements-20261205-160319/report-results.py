"""Produce report tables from real runs and resource logs using Python's stdlib."""
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path


def avg_sd(values):
    if not values:
        return "N/A"
    avg = statistics.mean(values)
    return f"{avg:.3f} ± {statistics.stdev(values):.3f}" if len(values) > 1 else f"{avg:.3f} (n=1)"


def memory_mib(text):
    match = re.fullmatch(r"([\d.]+)\s*([kKMGT]?i?B)", text.strip())
    if not match:
        return None
    scale = {"B": 1, "kB": 1000, "KB": 1000, "MB": 1e6, "GB": 1e9,
             "KiB": 1024, "MiB": 1024**2, "GiB": 1024**3, "TiB": 1024**4}
    return float(match[1]) * scale.get(match[2], 1) / 1024**2


def resource_rows(folder):
    header, samples = None, []
    file = folder / "vmstat.txt"
    if file.exists():
        for line in file.read_text().splitlines():
            parts = line.split()
            if "us" in parts and "sy" in parts and "id" in parts:
                header = parts
            elif header and len(parts) == len(header) and all(p.lstrip("-").isdigit() for p in parts):
                row = dict(zip(header, map(int, parts)))
                samples.append(row["us"] + row["sy"])
    # First vmstat record summarizes time since boot, not the measured window.
    samples = samples[1:]
    result = [("VM CPU us+sy (%)", avg_sd(samples))]
    containers = defaultdict(lambda: {"cpu": [], "mem": []})
    stats = folder / "docker-stats.jsonl"
    if stats.exists():
        for line in stats.read_text().splitlines():
            if not line.startswith("{"):
                continue
            row = json.loads(line)
            item = containers[row["Name"]]
            item["cpu"].append(float(row["CPUPerc"].rstrip("%")))
            mem = memory_mib(row["MemUsage"].split("/")[0])
            if mem is not None:
                item["mem"].append(mem)
    for name, item in containers.items():
        result += [(name + " CPU (%)", avg_sd(item["cpu"])), (name + " memory (MiB)", avg_sd(item["mem"]))]
    return result


def main(root):
    fields = [("HTTP p50 ms", "latency", "p50_ms"), ("HTTP p95 ms", "latency", "p95_ms"),
              ("TCP forward Mbps", "tcp-forward", "receiver_mbps"),
              ("TCP reverse Mbps", "tcp-reverse", "receiver_mbps"),
              ("UDP10 loss %", "udp-10M", "lost_percent"),
              ("UDP50 loss %", "udp-50M", "lost_percent"),
              ("Stability success %", "stability", "success_pct")]
    groups = defaultdict(list)
    seen = set()
    for path in sorted(root.glob("*/summary.json")):
        meta = dict(line.split("=", 1) for line in (path.parent / "metadata.txt").read_text().splitlines() if "=" in line)
        key = (meta["method"], meta["repeat"])
        if key in seen:
            raise SystemExit(f"Duplicate {key}: archive the superseded run outside this input folder before aggregating.")
        seen.add(key)
        groups[meta["method"]].append((path.parent.name, json.loads(path.read_text())))
    print("# Measured performance\n\nMean ± sample SD across runs; p95 column aggregates per-run p95.\n")
    print("| Mode (runs) | " + " | ".join(f[0] for f in fields) + " |")
    print("|---|" + "---|" * len(fields))
    for method in ["direct", "overlay", "encrypted"]:
        runs = groups[method]
        cells = []
        for _, section, field in fields:
            values = [d.get(section, {}).get(field) for _, d in runs]
            good = [v for v in values if isinstance(v, (float, int))]
            cell = avg_sd(good)
            if len(good) != len(runs):
                cell += f" [valid {len(good)}/{len(runs)}]"
            cells.append(cell)
        print(f"| {method} ({len(runs)}) | " + " | ".join(cells) + " |")
    print("\n## Run provenance and stability\n")
    for method, runs in groups.items():
        for name, data in runs:
            s = data.get("stability", {})
            print(f"- {name}: attempts={s.get('attempts')}, failures={s.get('failures')}, longest failure streak={s.get('longest_failure_streak_requests')} requests.")
    print("\n## Resource windows\n\nWithin-window mean ± sample SD; VM CPU and container CPU use different denominators. Compare idle and busy windows with matching tags.\n")
    print("| Window | Metric | Mean ± SD |\n|---|---|---|")
    for folder in sorted(root.glob("resources-*")):
        for metric, value in resource_rows(folder):
            print(f"| {folder.name} | {metric} | {value} |")
    print("\nN/A means missing measurement, not zero. Inspect raw results and trial counts before drawing conclusions.")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "results"))
