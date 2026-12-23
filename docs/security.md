# Service exposure

The experiment checked whether the processor could still use the data API after removing host port mappings. Both tests ran from the processor container on A toward B's private address, with the same host firewall policy.

| Configuration | B TCP 8080 | B TCP 5201 | Application check from A |
|---|---|---|---|
| [Direct](../benchmarks/security/direct-scan.txt) | Open | Open | [256 readings via host IP](../benchmarks/security/direct-app-check.json) |
| [Overlay](../benchmarks/security/overlay-scan.txt) | Filtered | Filtered | [256 readings via Docker DNS](../benchmarks/security/overlay-app-check.json) |

The direct run published the data API and iperf3 on all interfaces. Docker forwarded traffic to the containers even with a default-deny UFW input policy. The current Compose files bind direct ports to B's configured private address by default. Other hosts that can reach that address may still connect. Restrict access at the network boundary and verify it from the relevant client.

In overlay mode, Compose removes B's port mappings. Both TCP checks received no reply, while the application still returned the same mean temperature through `data:8000`. A filtered result describes this path from A at measurement time. It does not establish what another client could reach or how UDP behaved.

## Deployment controls

- **Application** — The API serves synthetic data over HTTP without authentication. Keep it on a trusted network. Use authenticated TLS for sensitive data or external clients.
- **Container privileges** — The application image runs as UID 10001. Compose drops capabilities, disables privilege escalation and provides writable temporary storage on an otherwise read-only filesystem.
- **Cluster** — Limit Swarm control, discovery and overlay traffic to the two peers. Only the encrypted network requests IPsec for inter-host application traffic. Both networks are attachable, so access to the Docker daemon is privileged.
- **Monitoring** — The processor, Prometheus and Grafana publish on A's loopback interface. The recorded local Grafana health check succeeded while the request from B timed out. That observation alone cannot separate the effects of loopback binding and firewall policy.
- **Credentials** — Keep local environment files and join tokens private. Rotate exposed tokens on the manager and review cluster membership.

See [deployment](deployment.md) for the port matrix and [monitoring](monitoring.md) for SSH forwarding.
