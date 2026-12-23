# Monitoring and incident analysis

Prometheus scrapes `processor:8000/metrics` every five seconds. Grafana loads the [dashboard](../monitoring/dashboards/lab.json) and data source automatically. The processor records request duration, request count, failures and response bytes. Health checks and scrapes do not count toward traffic.

## Open the dashboard

Start both hosts in [overlay mode](deployment.md). On A, run `make monitor-up MODE=overlay`. On your workstation, forward the loopback ports through SSH, replacing `user@host-a` with your login.

```bash
ssh -N -L 3000:127.0.0.1:3000 -L 9090:127.0.0.1:9090 user@host-a
```

Keep the tunnel open. Check [Prometheus targets](http://127.0.0.1:9090/targets) for [a healthy processor](assets/screenshots/prometheus-target-up.png). Open [Grafana](http://127.0.0.1:3000/d/docker-networking-lab), sign in as `admin` with the configured password, and select the last 15 minutes.

## Reproduce the slowdown

On B, start with `make delay-off MODE=overlay`. On A, run the following command and leave it running.

```bash
make load MODE=overlay DURATION=360
```

On B, inject and remove the delay at the indicated elapsed times.

| Elapsed | Action on B | Expected observation |
|---|---|---|
| 0–120 s | Leave delay off | [Baseline](assets/screenshots/baseline.png) near five requests per second |
| 120 s | `make delay-on MODE=overlay` | [Delay](assets/screenshots/delay.png) raises p95 and reduces request rate |
| 240 s | `make delay-off MODE=overlay` | [Recovery](assets/screenshots/recovery.png) restores the original rate |

After 360 seconds, inspect `results/monitor-load-*.csv` on A. If interrupted, remove the delay on B before running other experiments. Stop monitoring on A with `make monitor-stop MODE=overlay`.

## Recorded incident

![Full Grafana incident with latency, request rate, error rate and response bytes](assets/screenshots/full-incident.png)

| Phase | Requests | Client p50 | Client p95 | Approx. rate |
|---|---:|---:|---:|---:|
| Baseline | 597 | 11.7 ms | 14.3 ms | 4.95 req/s |
| Upstream delay | 235 | 514.0 ms | 517.6 ms | 1.95 req/s |
| Recovery | 587 | 12.0 ms | 13.7 ms | 4.94 req/s |

The [client log](../benchmarks/monitoring/requests.csv) spans 09:36:21–09:42:21 UTC on 5 December 2026. The screenshot uses UTC+7. The first and last requests above 400 ms delimit the slow phase. These are inferred boundaries because the exact toggle times were not logged. The [replay test](../tests/test_evidence.py) uses inclusive percentile interpolation for this trace.

**Why did throughput fall without errors?** The client waits for each response before sending another and spaces starts at least 200 ms apart. A response taking about 514 ms limits it to roughly 1.95 requests per second. All 1,419 requests succeeded. The response-bytes panel follows that rate and excludes network headers.

**Why did Grafana show nearly one second?** The processor histogram groups the slow observations between 0.5 and 1 second. Prometheus interpolates within that wide bucket over a rolling minute. The client CSV retains individual durations. Use the dashboard to identify the incident and the CSV to quantify it. The controlled change on B and subsequent recovery identify the source of this slowdown.
