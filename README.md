# Docker Networking & Performance Analysis

> How much throughput does an encrypted Docker overlay cost, and which ports can you stop publishing?

Two Linux hosts run the same sensor workload over published ports, a VXLAN overlay, and an IPsec-encrypted overlay. In this experiment, moving to VXLAN removed both published services on the data host and reduced forward TCP goodput by **4.1%**. With encryption enabled, goodput was **30.2% below the direct baseline**.

[Run the demo](#quick-start) · [Reproduce the benchmarks](docs/benchmarking.md) · [Inspect the data](benchmarks/README.md)

---

## Architecture

```mermaid
flowchart TD
    C["Local client"] -->|"GET /summary"| P
    subgraph A["Host A · Swarm manager"]
        P["Processor API"]
        T["Benchmark client in processor"]
        M["Prometheus"] -->|"Scrape /metrics every 5 s"| P
        G["Grafana"] -->|"Query"| M
    end
    subgraph B["Host B · Swarm worker"]
        D["Data API"]
        I["iperf3 server"]
    end
    P -->|"GET /readings"| D
    T -->|"HTTP latency"| D
    T <-->|"TCP and UDP"| I
```

The processor fetches 256 synthetic temperature readings and returns their mean. Only the network path changes. Compose starts the containers on each host. Swarm provides the two attachable overlay networks.

| Mode | How the processor reaches the data API | Ports published on B |
|---|---|---|
| `direct` | Host B's private IP on port `8080` | `8080/tcp`, `5201/tcp+udp` |
| `overlay` | `http://data:8000` over VXLAN | None |
| `encrypted` | Same service name over VXLAN with IPsec | None |

## Benchmark results

| Configuration | HTTP p50 | HTTP p95 | TCP A → B | TCP B → A | UDP loss at 50 Mb/s |
|---|---:|---:|---:|---:|---:|
| Direct | 1.39 ms | 1.65 ms | 3.70 Gb/s | 3.69 Gb/s | 0% |
| Overlay | 1.69 ms | 2.23 ms | 3.55 Gb/s | 3.49 Gb/s | 0% |
| Encrypted overlay | 1.72 ms | 2.09 ms | 2.58 Gb/s | 2.52 Gb/s | 0.035% |

Each configuration completed **120 of 120** stability requests. On host A, VM CPU usage rose by 1.14 percentage points over idle in direct mode and 4.20 points with encryption. The processor container's own CPU usage fell during the encrypted run. Looking only at container CPU would have missed the increase on the host.

> [!NOTE]
> One run per configuration on two Ubuntu ARM64 VMs sharing an Apple M4 host. HTTP timings include connection setup and application work. The results describe this testbed and cannot establish small differences between modes.

[Measurement protocol and CPU breakdown](docs/benchmarking.md) · [Port exposure before and after](docs/security.md)

## Diagnosing a slow upstream

Adding 500 ms to the data service raised request p95 from **14.3 to 517.6 ms**. The client completed fewer requests per second, yet all 1,419 requests succeeded. Removing the delay brought p95 back to **13.7 ms**.

![Grafana showing the latency spike, lower request rate, zero errors and recovery](docs/assets/screenshots/full-incident.png)

Grafana estimated nearly one second at the peak. The [incident analysis](docs/monitoring.md) explains why the histogram and the client log differed.

---

## Quick start

```bash
git clone https://github.com/ngpnduy/docker-networking.git
cd docker-networking
make sample
```

**Explore the recorded runs** with Python 3.10+ and Make. `make sample` regenerates the comparison from the checked-in data without starting Docker.

**Run the application locally** with a running Docker Engine.

```bash
make demo
```

This builds one image, runs both roles on a temporary bridge, verifies the response, and removes the containers and network. No host ports are published.

```json
{
  "source": "http://data:8000",
  "count": 256,
  "mean_temperature": 24.390625,
  "method": "bridge"
}
```

**Run across two hosts** after following the [deployment guide](docs/deployment.md) to configure `.env` and initialize Swarm. Start B first.

```bash
# Host B
make up-b MODE=overlay

# Host A
make up-a MODE=overlay
make check MODE=overlay
make benchmark MODE=overlay RUN=r1
```

## Development

| Command | What it checks |
|---|---|
| `make test` | API behavior, failure handling, measurement parsing and recorded results |
| `make validate` | Bash syntax, Compose paths, DNS aliases and port bindings across all six host configurations |
| `make demo` | Image build and a complete request through both containers |

[CI](.github/workflows/ci.yml) runs these checks on pushes and pull requests to `main`. Cross-host measurements require two Linux hosts.

[Deployment](docs/deployment.md) · [Benchmarking](docs/benchmarking.md) · [Monitoring](docs/monitoring.md) · [Security](docs/security.md) · [Troubleshooting](docs/troubleshooting.md)

## Credits

Built by Duy, TrungChamLuoi, kgbao0905 and thnguyen0405. The [original project history](https://github.com/ngpnduy/docker-networking/commits/archive/assignment/) preserves the team's individual contributions.
