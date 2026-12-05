# Task 5 — Monitoring and observability (DRAFT — replace every [ ] with real data)

## 5.1 Monitoring architecture

Prometheus and Grafana run as containers on VM A (dn-a), bound to loopback and reached from the Mac through an SSH tunnel that is not part of the measured data path. Prometheus scrapes the processor container's `/metrics` endpoint (`processor:8000`) every 5 s. Grafana is provisioned automatically with a Prometheus datasource and the "Docker Networking Lab" dashboard. Requests to `/metrics` and `/health` are excluded from the application counters, so the dashboard reflects only `/summary` traffic.

[Figure 5.1 — Monitoring architecture: Grafana → Prometheus → processor /metrics; processor → data service on VM B]
[Figure 5.2 — Prometheus targets page showing processor:8000 UP]

## 5.2 Collected metrics

| Panel | PromQL basis | Unit | What it shows |
|---|---|---|---|
| HTTP transaction p95 | `histogram_quantile(0.95, sum by (le, method) (rate(lab_request_duration_seconds_bucket[1m])))` | s | 95th-percentile time to serve `/summary`, including the upstream call to B |
| Processed requests / second | `sum by (method) (rate(lab_requests_total[1m]))` | req/s | Rate of successfully processed requests |
| Failed requests / second | `sum by (method) (rate(lab_errors_total[1m]))` | req/s | Errors returned by the application (e.g. upstream unavailable) |
| Response bytes / second | `sum by (method) (rate(lab_response_bytes_total[1m]))` | B/s | Application response volume from A (not total NIC traffic) |

The p95 value is estimated from histogram buckets and therefore differs slightly from a p95 computed directly from the load-generator CSV. Because the panels use a 1-minute rate window, changes appear on the graphs with up to about one minute of delay.

## 5.3 Experiment: injected upstream delay

We ran a closed-loop load generator inside the processor container for 360 s (target one request every 0.2 s; a new request is only sent after the previous one completes). The scenario was run in [direct/overlay] mode:

| Phase | UTC time | Action |
|---|---|---|
| Baseline | [ ] | No fault |
| Fault | [ ] | `lab.sh delay-on` on VM B: data service adds 500 ms per `/readings` request |
| Recovery | [ ] | `lab.sh delay-off` on VM B |
| End | [ ] | Load generator stops |

[Figure 5.3 — Grafana dashboard covering baseline, injected delay and recovery]

## 5.4 Results and diagnosis

At [UTC], we injected a 500 ms delay in the data service. The dashboard showed request p95 increasing from [X] s to [Y] s, while the processed request rate fell from [A] to [B] req/s. The rate fell because the load generator is closed-loop: each slower request delays the next one. It does not indicate a throughput limit of the network. Failed requests stayed at [0 / value]. After removing the delay at [UTC], both metrics returned to about [X'] s and [A'] req/s within [N] s, consistent with the 1-minute rate window.

The dashboard detected the symptom: the application became slower. The latency increase alone did not prove a network fault. The cause was localized to the upstream data service by correlating the controlled intervention timeline with the container logs of the processor and data services. The fix was to remove the delay, and recovery was confirmed on the same panels.

## 5.5 Limitations

- The incident was intentionally injected to validate the monitoring setup; it is not a spontaneous failure or evidence of packet loss.
- Metrics are application-level; host CPU/RAM were measured separately in Task 3 (docker stats + vmstat), not by this dashboard.
- Both VMs share one Mac, so absolute latency values do not generalize to physical hosts.
- [Optional improvement: alert rule, e.g. p95 > 0.3 s for 1 min, or cAdvisor/node-exporter for resource metrics.]
