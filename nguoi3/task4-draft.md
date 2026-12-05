# Task 4 — Container security analysis (DRAFT, Person 3)

Theory (4.1–4.4) plus the hands-on test run in milestone M4 on 2026-12-05 (4.5). All numbers in 4.5 come from the evidence folder `docker-security-evidence-20261205-161821/` pushed by Person 1; paths below are relative to that folder. Notes for Person 4 are at the end and must be deleted before the PDF is exported.

---

In this task we evaluate the security of the networking setup built in Task 3. The testbed is a MacBook Air (Apple M4, 16 GB RAM, macOS 26.6.2) running two ARM64 Ubuntu virtual machines in UTM 4.7.5, each with 4 vCPUs and about 5.3 GiB of RAM, and Docker Engine 29.10.1. VM A (dn-a, 192.168.64.9) runs the processor container, and VM B (dn-b, 192.168.64.11) runs the data container and an iperf3 server. The two VMs communicate in three configurations: direct (port mapping, where B publishes TCP 8080 for the data service and TCP/UDP 5201 for iperf3 on 0.0.0.0), overlay (a Docker Swarm overlay network where B publishes no ports), and encrypted overlay (the same overlay with `--opt encrypted`). The data service speaks plain HTTP without authentication and only returns synthetic sensor readings, so no real personal data is at risk. Even so, the same design patterns are used in real systems, so we analyze them as if the data were sensitive.

## 4.1 Risks of exposed ports and default bridge networks

When a port is published with `-p`, Docker creates DNAT rules in iptables so that traffic arriving at the host port is forwarded to the container. By default `-p` binds to 0.0.0.0, which means every network interface of the host. In our direct configuration this is exactly what happens on VM B: ports 8080 and 5201 are reachable by any machine that can route to B, not only by VM A. Since the data service has no authentication and no TLS, anyone who can reach port 8080 can read its responses, and anyone who can reach port 5201 can start an iperf3 test that consumes bandwidth and CPU on B. In a real deployment the same mistake often happens with databases, caches and admin dashboards, which are published for convenience during development and then forgotten.

A second risk is that published ports are often not protected by the host firewall in the way people expect. Docker inserts its own rules into the nat table and the FORWARD chain. Traffic to a published port is forwarded to the container, so it does not pass through the INPUT chain where tools like UFW usually place their rules. As a result, a port can stay reachable from outside even though UFW denies incoming traffic by default. The correct place for filtering published traffic is the DOCKER-USER chain, or the port should simply not be published. Section 4.5 shows that this happened in our own lab.

The default bridge network (docker0) has its own risks. All containers started without the `--network` option join this network, and by default inter-container communication is enabled, so every container can open connections to every port of the other containers on it. There is no internal firewall between them. If one container is compromised, for example through a vulnerable web application, the attacker can use it to scan and attack the other containers on the same bridge. The default bridge also has no built-in DNS for container names, which pushes people to hard-code IP addresses or use the deprecated `--link` option. Finally, the bridge is a Layer 2 segment, so a container that has the NET_RAW capability, which Docker grants by default, can send raw packets such as forged ARP replies to its neighbors. User-defined bridge networks reduce these problems because containers on different user-defined networks cannot reach each other, but containers inside the same network can still talk freely, so network segmentation must be designed on purpose.

## 4.2 Weaknesses in overlay and MACVLAN networks

An overlay network carries container traffic between hosts by encapsulating Ethernet frames in VXLAN packets over UDP port 4789. Docker Swarm protects its control plane: management traffic on port 2377 uses mutual TLS, and the Raft log on manager nodes is encrypted. However, the data plane is not encrypted by default. Anyone who can capture traffic on the underlay network between the hosts can read the application data inside the VXLAN packets, which in our case is plain HTTP between the processor and the data service. VXLAN also has no authentication of its own, so if UDP 4789 is reachable from an untrusted network, an attacker may be able to inject crafted packets into the overlay. The option `--opt encrypted` adds IPsec (ESP) between the nodes and Swarm rotates the keys periodically, but it costs extra CPU, and it only protects traffic between nodes. Traffic between two containers on the same node and the traffic inside each container are still plain text. In our lab, `docker network inspect` confirms that only `dn-encrypted` carries the `encrypted` option; `dn-overlay` (VNI 4097) does not (`a/results/security-evidence/overlay-config.txt`).

Other weaknesses of overlay networks come from how they are managed. Both of our overlay networks are created as attachable (`attachable=true` in the same file) so that containers started with Compose can join them. This means any user who can run Docker commands on a Swarm node can attach a new container to the overlay and talk to all services on it, because joining a network is not the same as being authenticated by the application. The Swarm join token is also a secret: a leaked worker token, together with network access to port 2377, allows a foreign machine to join the cluster as a worker. The ports 2377/tcp, 7946/tcp and udp, and 4789/udp must stay open between the nodes, so they become part of the attack surface even when no application port is published.

MACVLAN gives each container its own MAC address and an IP address on the physical LAN. We did not deploy MACVLAN in our measurements, but its weaknesses are important for the comparison. A MACVLAN container is directly exposed to every device on the same Layer 2 segment, and its traffic does not go through the port publishing and filtering rules that Docker creates on the host, so the container has to protect itself like any other machine on the network. Because it sits on Layer 2, a compromised MACVLAN container can try ARP spoofing or MAC spoofing against other hosts, including the default gateway, and can see broadcast traffic of the segment. MACVLAN also requires promiscuous mode on the parent interface and manual IP planning. Mistakes in the IP range can cause address conflicts with real devices or with the DHCP pool, which is both an availability problem and a way for traffic to reach the wrong machine.

## 4.3 Possible attack scenarios

**ARP spoofing.** On a Layer 2 network such as a bridge or a MACVLAN segment, hosts learn the MAC address of an IP address through ARP, and ARP replies are not authenticated. An attacker who controls a container with the NET_RAW capability can send forged ARP replies that claim the IP address of another container or of the gateway. The victims then send their frames to the attacker, who can read, modify or drop them before forwarding them (a man-in-the-middle attack). This requires the attacker to be on the same Layer 2 segment and to have raw socket capability, so it does not work against our lab containers, which run with `cap_drop: ALL`. It remains a realistic threat for containers started with default settings.

**Sniffing.** If an attacker can capture packets on a path that carries plain-text traffic, the content is fully exposed. In the direct configuration the HTTP traffic between A and B crosses the virtual network of the Mac in plain text. In the normal overlay configuration the same HTTP payload is still readable inside the VXLAN packets on UDP 4789. Only the encrypted overlay hides the payload between the nodes, and even then a capture taken inside a container or on its veth interface would show plain HTTP. Sniffing needs a suitable position: on a modern switched network a container does not automatically see all traffic, so the attacker usually needs access to the host, the underlay link, or a Layer 2 attack such as ARP spoofing first.

**Misconfigurations.** In practice, most container incidents come from configuration mistakes rather than advanced attacks. Typical examples relevant to our setup are: publishing an internal service on 0.0.0.0 and believing the host firewall protects it; publishing monitoring dashboards such as Grafana with weak or default passwords; exposing the Docker API on TCP 2375 without TLS, which gives remote root access to the host; mounting the Docker socket into a container, which has the same effect; leaking the Swarm join token or a Grafana password in a screenshot; and cloning virtual machines without regenerating their identity. Cloned VMs share the same SSH host keys, which makes it possible to impersonate one VM to clients of the other, and a duplicated machine ID or Swarm state causes nodes to be confused with each other. Another simple but serious scenario is resource abuse: an open iperf3 port on 5201 lets anyone generate heavy traffic and slow down the host, which is a small denial-of-service risk.

## 4.4 How to secure container communication

**Firewalls and reducing exposed ports.** The most effective measure is to publish only what must be public. Internal services such as databases or the data service in our lab should be reached through a private Docker network (user-defined bridge or overlay) instead of host ports. When a port must be published, it should be bound to a specific interface, for example `-p 127.0.0.1:8080:8000` or the private IP of the host, instead of 0.0.0.0. Filtering of published traffic should be done in the DOCKER-USER chain, and the Swarm ports 2377, 7946 and 4789 should be allowed only between the cluster nodes. Every firewall change should be verified with a real scan from the point of view of a client, not only by reading the rules.

**TLS and encryption.** Traffic that carries sensitive data should be encrypted. Between hosts, the overlay option `--opt encrypted` protects the data plane with IPsec, and a VPN such as WireGuard can protect all traffic between machines. These measures protect the link, but they do not prove who the client is. For end-to-end protection, services should use TLS, and in a microservice system mutual TLS (often provided by a service mesh) lets both sides verify each other with certificates. Public web services should sit behind a reverse proxy that terminates TLS.

**Access control and least privilege.** Networks should be segmented by tier, for example a frontend network and a backend network where only the API container joins both, and backend networks can be created with `--internal` so they have no route to the Internet. Applications should authenticate their clients instead of trusting anyone who can reach the port. On the container side, the principle of least privilege applies: run as a non-root user, drop all capabilities that are not needed (especially NET_RAW and NET_ADMIN), use read-only file systems and no-new-privileges, and set memory and CPU limits. Access to Docker itself must be restricted, because any user who can run Docker commands or reach the Docker socket effectively has root on the host. Secrets such as join tokens and passwords should be rotated if they are exposed (for example with `docker swarm join-token --rotate worker`) and must be hidden in screenshots.

**What our lab already applies.** The application containers run as a non-root user, with `cap_drop: ALL`, a read-only file system, `no-new-privileges` and memory and CPU limits. Grafana, Prometheus and the processor port are bound only to the loopback interface of VM A and are opened from the Mac through an SSH tunnel. The Docker API is not published. UFW is active on both VMs with a default policy of deny for incoming and routed traffic, and the Swarm ports (2377 on the manager, 7946, 4789 and ESP on both nodes) are allowed only from the peer VM's address (`a/results/security-evidence/ufw-a.txt`, `b/results/security-evidence/ufw-b.txt`). The overlay modes remove the host port mappings of the data and iperf3 containers on VM B, and the encrypted mode adds IPsec between the two nodes. The remaining weaknesses are that the data service still uses plain HTTP without authentication, and that the direct mode publishes its ports on all interfaces. The hands-on test below measures the effect of removing these port mappings.

## 4.5 Hands-on test: port scan before and after removing port mapping

**Goal.** Check whether the published ports of VM B are reachable from another container in direct mode, and whether removing the port mappings (overlay mode) closes them while the application keeps working.

**Method.** The scan runs inside the processor container on VM A, which plays the role of a container controlled by an attacker. The script `scripts/security-scan.sh <mode>` executes `nmap --unprivileged -sT -Pn -p 8080,5201 192.168.64.11` (Nmap 7.93, TCP connect scan, no host discovery) and then calls `/summary` from the same container as a positive application check. We ran it once in direct mode and once in overlay mode, after the Task 3 measurement session (about 08:42–09:02 UTC) and before monitoring was started for Task 5, so no other workload ran at the same time. Before the scan we recorded the published ports on B with `docker ps` and the firewall state of both VMs with `sudo ufw status verbose`.

**Firewall state during the test.** UFW was active on VM B with `Default: deny (incoming), allow (outgoing), deny (routed)`. Its rules allow only SSH from the Mac (192.168.64.1), the Swarm ports and ESP from VM A, and 80/tcp and 53/tcp+udp from the local subnet. There is no rule that allows 8080 or 5201 (`b/results/security-evidence/ufw-b.txt`).

Table 4.2. Port scan from the processor container on VM A to VM B (192.168.64.11)

| Mode | Scan time (UTC) | Host ports published by B | 8080/tcp | 5201/tcp | Scan duration | Application check (`/summary`) |
|---|---|---|---|---|---|---|
| Direct (before) | 2026-12-05 09:13:25 | `0.0.0.0:8080->8000/tcp`, `0.0.0.0:5201->5201/tcp+udp` | open | open | 0.03 s | count = 256, source `http://192.168.64.11:8080` |
| Overlay (after) | 2026-12-05 09:14:54 | none (only exposed `8000/tcp`) | filtered | filtered | 3.02 s | count = 256, source `http://data:8000` |

Evidence: `a/results/security-direct-20261205T091325Z/` and `a/results/security-overlay-20261205T091454Z/` (`scan.txt`, `app-check.json`); `b/results/security-evidence/direct-ports-b.txt` and `overlay-ports-b.txt`.

**Before: Docker published ports bypassed UFW.** In direct mode both ports were open even though UFW on B denies incoming connections by default and has no rule for 8080 or 5201. The connections were accepted because Docker's DNAT rules forward the traffic to the containers through the FORWARD path, so UFW's INPUT rules are never applied to it. This confirms the risk described in 4.1 with our own configuration: reading `ufw status` alone would have suggested that these ports were blocked. An open port only proves that a TCP connection can be made; it does not prove that the service has an exploitable vulnerability. In our case the data service would return its readings to any client, because it has no authentication.

**After: without port mapping the firewall takes effect.** In overlay mode B publishes no host ports, so a connection to 192.168.64.11:8080 or :5201 is no longer translated to a container and is handled by the host itself. UFW drops these packets silently, so Nmap received no reply and reported the ports as `filtered`, not `closed`. The longer scan duration (3.02 s instead of 0.03 s) and the missing latency in "Host is up." are consistent with this: Nmap waited for replies that never came, and it only treated the host as up because of `-Pn`. At the same time the application check still returned 256 readings, now from `http://data:8000`, which shows that the processor reaches the data service by name over the overlay network and no longer uses B's host ports. Because the positive check succeeded, the change in scan result is caused by removing the port mappings and not by a broken service.

**Additional check: monitoring endpoints are not exposed.** With monitoring running, `docker ps` on VM A shows that Grafana, Prometheus and the processor are published only on 127.0.0.1 (`127.0.0.1:3000`, `127.0.0.1:9090`, `127.0.0.1:8081`), and a local request to `http://127.0.0.1:3000/api/health` returned `"database": "ok"` (Grafana 12.1.1). The same request from VM B to `http://192.168.64.9:3000/api/health` failed with "Connection timed out after 3005 milliseconds" (`a/results/security-evidence/monitoring-ports-a.txt`, `grafana-local-a.json`; `b/results/security-evidence/grafana-from-b.txt`). Grafana is therefore protected by two layers: it listens only on loopback, and UFW on A drops unsolicited incoming traffic. The timeout (rather than "connection refused") shows that the firewall dropped the packet first; this single test cannot show which of the two layers would have stopped the request on its own.

**Conclusion.** Removing the port mappings removed ports 8080 and 5201 from the surface that other machines can reach on VM B's address, while the distributed application kept working over the overlay network. The test also showed that the host firewall alone did not protect the published ports in direct mode.

**Limitations.** Only two TCP ports were scanned, and only from VM A, which is a trusted cluster member, not from a machine outside the lab network. UDP 5201 was not scanned. The Swarm ports (7946, 4789, ESP) remain open between the two nodes in overlay mode. A `filtered` result means that packets were dropped; it does not mean the host is secure in general. The test does not cover attacks from a container that is already attached to the overlay network, where the data service is still reachable over plain HTTP. We did not capture packets in this task; the presence of ESP traffic in encrypted mode is verified by the packet counts in Task 3.

## 4.6 Summary of risks and mitigations

Table 4.1. Summary of security risks and mitigations

| Risk | Condition and impact | Mitigation | Limitation |
|---|---|---|---|
| Ports published on 0.0.0.0 | Service reachable on every host interface; in direct mode HTTP on 8080 has no authentication | Do not publish internal services; bind to 127.0.0.1 or a private IP; TLS and authentication for public APIs | Some services must be public and still need application-level protection |
| Firewall bypass by Docker | Published traffic is forwarded and skips UFW rules on INPUT (observed in 4.5) | Filter in the DOCKER-USER chain; verify with a real scan | Rules must be maintained together with Docker |
| Default bridge | All containers can reach each other on any port; no name-based DNS | User-defined networks per application; `--internal` networks; `icc=false` | Containers in the same network can still talk freely |
| Unencrypted overlay data plane | VXLAN on UDP 4789 carries plain-text payload; no VXLAN authentication | `--opt encrypted` (IPsec); allow 4789 only between trusted nodes | Extra CPU cost; does not cover traffic inside a node |
| Attachable overlay and join token | Docker users can attach containers; a leaked token lets a machine join | Restrict Docker access; rotate join tokens; allow 2377 only from cluster nodes | Network access is not application authentication |
| MACVLAN exposure | Container directly on the LAN; host Docker rules do not apply; IP conflicts | VLANs, switch port security, DHCP snooping, Dynamic ARP Inspection, IP planning | Needs control of the physical network; not tested in our lab |
| ARP spoofing | Attacker on the same L2 segment with NET_RAW can redirect traffic | Drop NET_RAW; L2 protections; TLS so redirected traffic stays unreadable | Only reduces the impact if TLS is missing |
| Sniffing | Plain-text HTTP is readable on the host link and inside VXLAN | TLS or mutual TLS; encrypted overlay or VPN | An attacker with host access can still capture inside containers |
| Misconfiguration and secrets | Open Docker API 2375, Docker socket mounts, default dashboard passwords, tokens in screenshots | Never expose 2375; no socket mounts; strong passwords; bind dashboards to localhost; hide secrets | Depends on discipline and review of every change |
| Cloned VM identity | Same SSH host keys, machine ID or Swarm state on two VMs | Regenerate keys and machine ID before joining Swarm | Must be checked manually after every clone |

## Figures (screenshots from the M4 session, to be inserted by Person 4)

| Figure | Screenshot | Caption |
|---|---|---|
| 4.1 | dn-b, `docker ps` at 09:13:11 UTC | Published ports on VM B in direct mode: 8080 and 5201 are bound to 0.0.0.0. |
| 4.2 | dn-a, `security-scan.sh direct` at 09:13:25 UTC | Port scan from the processor container in direct mode: 8080 and 5201 are open and `/summary` returns 256 readings. |
| 4.3 | dn-b, `sudo ufw status verbose` | UFW on VM B is active with default deny, and no rule allows 8080 or 5201. |
| 4.4 | dn-b, `docker ps` at 09:14:43 UTC | Published ports on VM B in overlay mode: no host port mappings remain. |
| 4.5 | dn-a, `security-scan.sh overlay` at 09:14:54 UTC | The same scan in overlay mode: both ports are filtered while `/summary` still returns 256 readings from `data:8000`. |
| 4.6 | dn-a `docker ps` + local Grafana health; dn-b `curl` timeout | Monitoring services are bound to loopback on VM A and cannot be reached from VM B. |
| 4.7 (optional) | dn-a, `docker network inspect dn-overlay dn-encrypted` | Only dn-encrypted has the encrypted option; both overlay networks are attachable. |

## References

1. Docker Docs, "Packet filtering and firewalls", https://docs.docker.com/engine/network/packet-filtering-firewalls/
2. Docker Docs, "Bridge network driver", https://docs.docker.com/engine/network/drivers/bridge/
3. Docker Docs, "Overlay network driver", https://docs.docker.com/engine/network/drivers/overlay/
4. Docker Docs, "Manage swarm service networks" (encryption of overlay traffic), https://docs.docker.com/engine/swarm/networking/
5. Docker Docs, "Macvlan network driver", https://docs.docker.com/engine/network/drivers/macvlan/
6. Docker Docs, "Docker Engine security" and "Protect the Docker daemon socket", https://docs.docker.com/engine/security/ and https://docs.docker.com/engine/security/protect-access/
7. Nmap Reference Guide, "Port Scanning Basics" (open, closed, filtered states), https://nmap.org/book/man-port-scanning-basics.html
8. M. Mahalingam et al., "Virtual eXtensible Local Area Network (VXLAN)", RFC 7348, 2014.
9. D. Plummer, "An Ethernet Address Resolution Protocol", RFC 826, 1982.

## Reflection points from Person 3 (for Task 6)

- The most surprising result was that UFW showed "deny incoming" on VM B while Nmap still found 8080 and 5201 open. Reading firewall rules is not enough; the only reliable check is a scan from the client side.
- `closed` and `filtered` mean different things, and a scan result is only meaningful together with a positive check that the service still works. Without the `/summary` check, "filtered" could simply mean that the service had crashed.
- Running a scan on a shared lab needs coordination: the security test had to be scheduled outside the Task 3 measurement session, because scans and benchmarks would have disturbed each other.

---

## Notes for Person 4 (delete before export)

- Section numbering: the summary table is Table 4.1 and the scan table is Table 4.2; renumber if the final report uses one global counter.
- The UFW rules for 80/tcp and 53/tcp+udp on both VMs are not used by this lab. Person 1 should confirm why they exist before we mention them as an unnecessary rule; for now 4.5 only lists them.
- The screenshot of the `docker swarm join` command shared in the group chat shows the full worker token. Redact it in any figure, and rotate the token with `docker swarm join-token --rotate worker` if it was not done yet. Only add a sentence about the rotation to 4.3 after it has actually been done.
- The optional packet capture (plain HTTP readable in overlay, ESP only in encrypted) was not performed in M4. If Person 2's `overlay-check.sh` output is included in Task 3, 4.5 can refer to it for the ESP evidence.
