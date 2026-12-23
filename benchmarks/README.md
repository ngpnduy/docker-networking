# Recorded measurements

The reference session ran on 5 December 2026. The three configurations share one physical host and one run label (`r1`). Times in folder names are UTC.

| Directory | Contents |
|---|---|
| [performance](performance/) | HTTP samples, iperf3 end summaries, per-run metrics, and 12 idle/load windows across both VMs |
| [monitoring](monitoring/) | 1,419 client responses during the six-minute delay experiment |
| [security](security/) | TCP reachability observations and the matching application responses |

## Replay the results

Run from the repository root. Python's standard library is sufficient.

```bash
make test
make sample
python3 scripts/compare_modes.py benchmarks/performance --csv results/runs.csv -o results/comparison.md
python3 scripts/report_results.py benchmarks/performance > results/resources.md
```

The tests recompute every network summary from its inputs, then check the incident request counts and latency percentiles. The comparison command reads `summary.json` from each run and joins matching resource windows. Warnings about a single run are expected.

## Data preparation

The dataset retains HTTP samples, receiver statistics and the resource fields used by the analysis. The iperf3 JSON files contain aggregate end records. Container samples retain service names, CPU and memory. Repeated exports, container identifiers, full inspection dumps and unrelated logs are omitted. The [original snapshot](https://github.com/ngpnduy/docker-networking/tree/archive/assignment) preserves the unabridged measurements.

Use [the measurement guide](../docs/benchmarking.md) to collect new runs under `results/`. Keep that output separate from these reference data.
