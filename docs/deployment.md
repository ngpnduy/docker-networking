# Two-host deployment

Use two Linux hosts with distinct hostnames, private IPv4 addresses and Docker Engine installations. The reference setup used two Ubuntu ARM64 guests in UTM on a MacBook Air M4 with 16 GB of RAM. Each guest had four vCPUs and about 5.3 GiB of usable memory. A is the manager and processor, B is the worker and data source.

## Prepare both hosts

Clone this repository on each host and run commands from its root. Use Python 3.10+, Make, Bash, Docker Engine and Compose v2.24.4 or newer. The overlay files use `!reset` to remove published ports.

On a fresh Ubuntu guest, review and run `bash scripts/install-ubuntu.sh` if needed. It installs tools, enables Docker and SSH, and adds the current user to the Docker group. Membership grants root-equivalent access. Reconnect before running `docker info`.

```bash
cp .env.example .env
chmod 600 .env
```

Edit the file on both machines. The scripts source it as Bash, so use trusted, shell-compatible values. Assign `A_IP` and `B_IP` to the private addresses of the two hosts and set `GRAFANA_PASSWORD` to a unique value. Host A validates the password when loading Compose even if monitoring is stopped. Keep `.env` out of version control.

| Traffic | Allow between |
|---|---|
| TCP 2377 | B to A for Swarm management |
| TCP and UDP 7946 | Both directions for node discovery |
| UDP 4789 | Both directions for VXLAN |
| IP protocol 50 (ESP) | Both directions for encrypted overlays |
| TCP 8080 and TCP/UDP 5201 | A to B for direct mode only |

Restrict these paths to the private peer. Keep management access separate. For cloned VMs, verify unique network identities and addresses before creating the cluster.

## Direct mode

Swarm is optional for this step. Run the commands on the indicated hosts.

```bash
# B
make up-b MODE=direct

# A
make up-a MODE=direct
make check MODE=direct
```

Expect `"count": 256`, `"mean_temperature": 24.390625` and a source URL ending in `:8080`. The processor is available on A at `http://127.0.0.1:8081/summary`. The data service and iperf3 bind to `B_IP` by default.

## Overlay modes

On A, run `make swarm`. The script initializes a manager when needed, creates `dn-overlay` and `dn-encrypted` and prints the worker join command. Keep the token private. On B, run the printed command once, appending `--advertise-addr <B_IP> --data-path-addr <B_IP>` with B's actual IP. Confirm both nodes are Ready with `docker node ls` on A.

```bash
# B
make up-b MODE=overlay
bash scripts/overlay-check.sh b overlay

# A
make up-a MODE=overlay
make check MODE=overlay
bash scripts/overlay-check.sh a overlay
```

Repeat with `encrypted` in place of `overlay` on both hosts. The processor now resolves `data` and `iperf` through Docker DNS. The helper container keeps each attachable network visible to Compose on the worker. A successful check includes the expected network options, service discovery and a working application request.

## Stop the deployment

Use the active mode on each host. Stop any load generator first.

```bash
# A
make monitor-stop MODE=overlay
make down-a MODE=overlay

# B
make down-b MODE=overlay
```

This removes the application containers and local network helpers. Named monitoring volumes, Swarm membership, overlay networks and the files under `results/` persist. See [troubleshooting](troubleshooting.md) for startup or connectivity failures.
