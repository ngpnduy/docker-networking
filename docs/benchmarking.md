# Benchmark protocol

The experiment compares two communication mechanisms in three configurations. Direct mode publishes ports on B. Both overlay modes use the same Docker DNS names and differ in the IPsec setting. The benchmark client runs inside the processor on A.

## Reproduce a run

1. [Deploy the chosen mode](deployment.md) on B, then A. Verify the application with `make check MODE=direct` on A. Replace `direct` consistently when changing modes.
2. Stop monitoring on A with `make monitor-stop MODE=direct` and remove any injected delay on B with `make delay-off MODE=direct`. Keep other workloads idle.
3. Record an idle resource window on both hosts for at least 30 seconds. Stop each recorder with Ctrl+C.
4. Start the busy recorders, then launch the benchmark in a second terminal on A. Stop both recorders after the benchmark finishes.

```bash
# Host A, first terminal
bash scripts/resources.sh a direct-r1-idle
# After stopping the idle recorder
bash scripts/resources.sh a direct-r1-busy
```

```bash
# Host B
bash scripts/resources.sh b direct-r1-idle
# After stopping the idle recorder
bash scripts/resources.sh b direct-r1-busy
```

```bash
# Host A, second terminal
make benchmark MODE=direct RUN=r1
```

Use a different run label for each repeat of a mode. For repeated experiments, rotate the order of configurations across rounds. Keep CPU limits, image versions and guest resources fixed. Avoid running other tests during a measurement.

## What each measurement covers

| Measurement | Workload | Interpretation |
|---|---|---|
| HTTP latency | 10 warmups, then 100 sequential GETs to B's `/readings` | Connection setup, transfer, server work and JSON parsing |
| Application latency | Same sequence to A's `/summary` | Includes the upstream call and aggregation |
| TCP | One iperf3 stream in each direction, 20 seconds after 2 omitted seconds | Receiver goodput in decimal Mb/s |
| UDP | 10 and 50 Mb/s for 20 seconds each, 1,200-byte payloads | Receiver loss and jitter at the specified rates |
| Stability | One request per second for 120 seconds, 3-second timeout | Success fraction and longest consecutive failure streak |
| Resource use | `vmstat` and `docker stats` on each host | Mean VM CPU during load minus its idle mean, plus per-container CPU and memory |

The HTTP client opens a fresh connection for each request. The summary uses the median and nearest-rank p95 of successful requests. Failed attempts remain in the stability denominator. A timeout can reduce the number of attempts because the generator waits for the previous response.

## Combine measurements

Copy B's `results/resources-b-*` directories into A's `results/`, alongside the run folders and A's resource windows. Use one folder per mode, run label, host and phase. The comparison rejects duplicate runs and reports missing data as `N/A`.

```bash
make compare INPUT=results
python3 scripts/compare_modes.py results -o results/comparison.md --csv results/runs.csv
python3 scripts/report_results.py results > results/resources.md
```

For the [recorded experiment](../benchmarks/README.md), use `make sample`. With multiple runs the report shows means and sample standard deviations across runs. Each run contributes its own p95.

## What changed on the hosts

| Mode | Summary p50 / p95 (ms) | A CPU change (pp) | B CPU change (pp) | Processor CPU | Processor memory |
|---|---:|---:|---:|---:|---:|
| Direct | 1.84 / 2.17 | +1.14 | +1.23 | 5.34% | 23.3 MiB |
| Overlay | 2.16 / 2.55 | +1.39 | +1.00 | 5.07% | 23.6 MiB |
| Encrypted | 2.29 / 2.86 | +4.20 | +4.21 | 3.56% | 23.7 MiB |

VM CPU uses user plus system time and excludes the first `vmstat` row, which covers time since boot. Docker reports 100% per core. The VM and container percentages have different denominators. Host CPU includes kernel networking work. These mixed workload windows cannot isolate CPU time spent on IPsec.

The reference run used direct, overlay and encrypted modes in that order on one physical machine. There is no estimate of run-to-run variation. For example, encrypted overlay had a slightly lower `/readings` p95 than plain overlay, but a higher `/summary` p95. A single run cannot establish a latency ranking between them.
