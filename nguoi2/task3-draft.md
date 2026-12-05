# Task 3 — Overlay configurations and performance evaluation (DRAFT, Person 2)

Replace every `[ ]` with measured values from `results/task3-comparison.md` and evidence files. Delete the bracketed guidance notes in italics before handing over. Person 1 writes 3.1 (testbed) and the port-mapping part of 3.2; this draft covers the overlay part of 3.2, and 3.3–3.5.

---

## 3.2 Communication configurations (overlay part)

### Overlay network (VXLAN)

The second mechanism connects the two containers through a Docker overlay network. VM A initialises a Swarm (`docker swarm init --advertise-addr A_IP --data-path-addr A_IP`) and VM B joins as a worker. A then creates the network with `docker network create --driver overlay --attachable dn-overlay`. The `--attachable` flag lets standalone containers, not only Swarm services, connect to the network, so we keep deploying the application with Docker Compose on each VM and attach the containers to the Swarm-managed network. We did not use `docker stack deploy`; Swarm only provides the multi-host network and its key management.

On B, the overlay override removes all published ports of `data` and `iperf` and gives them the DNS aliases `data` and `iperf` on the overlay. The processor on A therefore calls `http://data:8000/readings`, and Docker's embedded DNS resolves the name to the container's overlay address `[10.0.x.y]`. Each Ethernet frame between the containers is wrapped in a VXLAN header and sent as UDP to port 4789 between the two VMs, so the packet seen on the VM NIC is `VM A IP → VM B IP, UDP/4789`, carrying the inner `container → container` frame. The Swarm control plane uses TCP 2377 (management) and TCP/UDP 7946 (node gossip).

Evidence: `results/check-a-overlay-[UTC]/check.txt` shows two Ready nodes, the overlay/attachable network, DNS resolution of `data` and `iperf`, an overlay interface MTU of `[1450]` bytes, and `/summary` returning `count=256`. `results/check-b-overlay-[UTC]/check.txt` shows that B publishes no host ports in this mode, so the traffic cannot be using port mapping. The capture on A's NIC counted `[N]` VXLAN packets and `0` ESP packets while sending 20 requests.

[Figure 3.x — Overlay path: processor (A) → overlay DNS `data` → VXLAN UDP/4789 between VM A and VM B → data container (B)]

### Encrypted overlay (IPsec variant)

The third configuration is the same overlay mechanism created with `--opt encrypted` (`dn-encrypted`). Docker then protects the VXLAN traffic between the nodes with IPsec ESP; the Swarm documentation states that these tunnels use AES in GCM mode and that managers rotate the keys every 12 hours. Without this option only the Swarm control and management traffic is encrypted; application data on an overlay is sent in clear inside VXLAN. We treat the encrypted overlay as a variant of the overlay mechanism used to measure the security/performance trade-off, not as an independent third mechanism.

Because our containers are standalone Compose containers rather than Swarm tasks, we verified on the wire that encryption actually applied: during 20 `/summary` requests the capture on A's NIC counted `[N]` ESP (IP protocol 50) packets and `[0]` cleartext VXLAN packets, and `ip xfrm state` listed `[k]` IPsec security associations (`results/check-a-encrypted-[UTC]/check.txt`). The firewall between the VMs must allow ESP in addition to the Swarm ports.

*[If the capture showed cleartext VXLAN in encrypted mode, replace the paragraph above with that finding and do not present the "encrypted" numbers as encrypted traffic.]*

---

## 3.3 Measurement protocol

All measurements run from inside the processor container on A towards B, so every configuration exercises the real container-to-container path. For each configuration we performed three runs in a rotating order (direct → overlay → encrypted; overlay → encrypted → direct; encrypted → direct → overlay) to spread drift in host load and temperature across configurations. Prometheus/Grafana were stopped and no scan or capture ran during a measurement. Each run executed `scripts/benchmark.sh` with identical parameters:

| Metric group | Tool and parameters | Reported value |
|---|---|---|
| Latency | `bench.py`: 10 warm-up + 100 sequential HTTP GET `/readings` (A → B), new TCP connection per request; also 100 GET `/summary` | p50 and p95 HTTP transaction time (ms), including TCP setup and application processing. Not ICMP RTT. |
| Throughput | `iperf3 -t 20 -O 2 -P 1`, forward (A → B) and reverse `-R` (B → A) | Receiver TCP goodput (Mbit/s), first 2 s omitted |
| Packet loss | `iperf3 -u -b 10M` and `-b 50M`, 1200-byte datagrams, 20 s | Receiver UDP datagram loss (%), jitter (ms) |
| Stability | GET `/readings` every 1 s for 120 s, 3 s timeout | Success rate (%), longest run of consecutive failed requests, p95 |
| Resource overhead | `vmstat 1` and `docker stats` every 2 s on **both** VMs, 30 s idle window then the whole benchmark window | Mean VM CPU (us+sy) busy − idle (percentage points); container CPU (%) and memory (MiB) |

The UDP payload is limited to 1200 bytes so that VXLAN (≈50 bytes) and ESP headers do not push packets beyond the 1500-byte underlay MTU. HTTP failures are not used as packet loss: TCP retransmits lost segments, so packet loss shows up as extra latency rather than failed requests. Values are reported as mean ± sample standard deviation over the three runs; the p95 columns are the mean of per-run p95 values. All tables are generated by `scripts/compare-modes.py` directly from the raw files listed in the appendix.

---

## 3.4 Results

**Table 3.x — Comparison of the communication configurations (mean ± SD, 3 runs each)**

| Configuration | HTTP p50 / p95 (ms) | TCP A→B / B→A (Mbit/s) | UDP loss 10 / 50 Mbit/s (%) | Stability success (%) / worst failure streak | VM CPU busy − idle, A / B (pp) |
|---|---|---|---|---|---|
| Port mapping | [ ] | [ ] | [ ] | [ ] | [ ] |
| Overlay (VXLAN) | [ ] | [ ] | [ ] | [ ] | [ ] |
| Encrypted overlay | [ ] | [ ] | [ ] | [ ] | [ ] |

*[Paste Table A from `task3-comparison.md`. Put Table C (per-node resources) and Table D (change vs port mapping) under it, and the per-run appendix at the end of the report.]*

**Table 3.y — Change relative to port mapping** *[paste Table D; explain `≈` in the caption: "difference within the run-to-run standard deviation"]*

[Optional Figure 3.y — bar chart of TCP throughput and p50 latency per configuration with SD error bars, from `task3-per-run.csv`]

Key observations *(state only what the tables show; keep each to one or two sentences)*:

1. **Latency.** Median HTTP latency was `[ ]` ms with port mapping, `[ ]` ms over the overlay and `[ ]` ms over the encrypted overlay (`[+x %]` / `[+y %]`). *[If Table D marks `≈`: "The difference is within run-to-run variation, so we cannot distinguish the configurations by latency in this setup."]*
2. **Throughput.** TCP goodput A→B dropped from `[ ]` to `[ ]` Mbit/s with the overlay and to `[ ]` Mbit/s with encryption. *[Mention whether reverse direction behaves the same.]*
3. **Packet loss.** At 10 Mbit/s all configurations lost `[ ]` % of datagrams; at 50 Mbit/s `[ ]`. *[If the Checks section reported that a configuration could not reach the offered rate, say so and do not compare loss at that rate.]*
4. **Stability.** Over `[ ]` requests per configuration the success rate was `[ ]`, with a longest failure streak of `[ ]` requests.
5. **Resource overhead.** During the benchmark, VM CPU on A rose by `[ ]` pp (port mapping), `[ ]` pp (overlay) and `[ ]` pp (encrypted); on B by `[ ]`, `[ ]`, `[ ]`. Container CPU changed much less (`[ ]`), which indicates that the extra work happens in the kernel (VXLAN encapsulation, IPsec), outside the container's cgroup accounting.

---

## 3.5 Discussion — which method for which scenario

### Why the numbers differ

*[Keep the sentences that match your results; mark expectations from documentation as such.]*

- **Port mapping** sends ordinary TCP/UDP between the VM addresses after a DNAT rule on B. It adds no tunnel header and is the baseline.
- **Overlay** adds VXLAN encapsulation and decapsulation in the kernel of both VMs and about 50 bytes per packet, which reduces the usable MTU (here `[1450]` bytes). We expected a small throughput reduction and a CPU increase; we observed `[ ]`.
- **Encrypted overlay** additionally encrypts and authenticates every packet with IPsec ESP. Docker's documentation warns that this has a non-negligible performance penalty. In our runs the cost appeared as `[lower throughput / higher VM CPU / no clear difference]`.
- Because both VMs run on one Mac, "network" traffic between them is copied through host memory and CPU. Throughput is therefore limited by CPU rather than by a physical link, which tends to magnify per-packet CPU costs such as encryption, and the absolute values do not represent two physical machines or the Internet.

### Sources of error and variability

- Run-to-run SD was largest for `[metric]` (`[± ]`). Possible causes recorded in the session log: `[host load / thermal throttling / memory pressure]`.
- Three runs per configuration are enough to see large effects but not to prove small differences; we treat differences within one SD as inconclusive.
- HTTP latency includes TCP connection setup and Python application time, so it is an end-to-end application measure, not network RTT.
- Busy resource windows average several workloads (HTTP, TCP, UDP, idle gaps); the busy − idle difference estimates the load of the whole benchmark, not the pure cost of one network path.
- Docker stats (100 % = one core) and vmstat (share of the VM) use different scales and were not combined.

### Recommendation by scenario

| Scenario | Recommended configuration | Reason (from our results + operational effort) |
|---|---|---|
| Small lab or a single service with a fixed endpoint between two hosts | Port mapping | Simplest to set up and debug; `[best/similar]` latency and throughput in our tests. Requires managing IPs/ports, and the published port is reachable by anyone who can reach the VM (see Task 4), so add TLS, authentication and firewall rules in real use. |
| Several services spread over multiple Docker hosts that must find each other | Overlay | Name-based service discovery, no published ports on B, one logical network across hosts. Costs: Swarm setup, extra ports (2377, 7946, 4789), MTU awareness; measured overhead `[ ]`. |
| Traffic between hosts crosses a network you do not fully trust (shared LAN, cloud) | Encrypted overlay | Protects application data between nodes without changing the application. Measured cost `[ ]`. It does not authenticate users or replace TLS between services; traffic inside one host is not encrypted. |
| Highest throughput / lowest latency on a trusted network | `[Port mapping or overlay, per Table D]` | `[ ]` |

*[Finish with 2–3 sentences: overall trade-off between simplicity, discovery and security, and the cost you actually measured.]*

### Limitations

- Two VMs on one Mac share CPU, memory and the virtual network; results compare configurations under identical conditions but do not generalise to physical hosts.
- Only two of the suggested mechanisms (port mapping and overlay) were implemented; the encrypted overlay is a variant of the second.
- Containers are standalone Compose containers attached to an attachable Swarm network, not Swarm services, so routing mesh, service load balancing and high availability were not evaluated.
- Measurements use synthetic data and a single TCP stream; multi-stream or larger payload workloads may behave differently.

---

### References for this section

- Docker Docs — Overlay network driver: https://docs.docker.com/engine/network/drivers/overlay/
- Docker Docs — Manage swarm service networks: https://docs.docker.com/engine/swarm/networking/
- Docker Docs — Swarm tutorial, open ports and ESP: https://docs.docker.com/engine/swarm/swarm-tutorial/
- iperf3 documentation: https://software.es.net/iperf/invoking.html
