# Troubleshooting

Start with the smallest failing path. A healthy processor can still fail to reach its upstream.

| Symptom | Check | Next step |
|---|---|---|
| Compose rejects the configuration | `docker compose version` and `make validate` | Use a Compose version supporting `!reset`. Set a nonempty `GRAFANA_PASSWORD` on A. |
| Docker permission denied after installation | `id -nG` and `docker info` | Reconnect to refresh Docker group membership. |
| Worker join times out | On A, run `docker node ls`. On B, run `docker info`. | Check the manager address and peer-scoped TCP 2377 access. A successful ping only checks ICMP. A join may continue in the background. |
| Overlay is missing on B | Inspect the Swarm state and local containers | Create networks on A first. Start B with the matching mode so the helper attaches before Compose starts. |
| `/health` works but `/summary` returns 502 | Check B's data container and the selected mode on both hosts | Verify `B_IP` in direct mode. For overlays, verify Docker DNS, UDP 4789, TCP/UDP 7946, MTU and ESP for encryption. |
| Dashboard tunnel reports connection refused | On A, inspect `docker ps` and `curl -fsS http://127.0.0.1:3000/api/health` | Restart monitoring in the active mode. Leave the SSH forwarding session open. |
| Dashboard is empty | Check the Prometheus target, time range and request traffic | Generate requests and allow a full minute for rate queries. Health checks do not increment counters. |
| Results show missing CPU values | Check both hosts' idle and busy folder names | Match the mode and run label exactly and copy B's resource windows into the same input directory. |

## Separate application and network failures

On A, compare the local endpoints after startup.

```bash
curl -fsS http://127.0.0.1:8081/health
curl -fsS http://127.0.0.1:8081/summary
curl -fsS http://127.0.0.1:8081/metrics
```

If only the summary fails, inspect the data service on B. If both hosts have working services, follow the [overlay checks](deployment.md#overlay-modes). A changed Grafana password in `.env` does not replace the administrator password in an existing Grafana volume.
