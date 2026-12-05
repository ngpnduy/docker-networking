# Nội dung bổ sung vào report hiện có

Đây là **template chưa có kết quả**. Giữ Task 1–2 của người đã viết; bổ sung đúng các chỗ trống. Kiểm tra Task 1 vẫn 1–2 trang và Task 6 300–400 từ. Không cần ép toàn bộ report theo giới hạn trang của Task 1.

## Task 3 — Distributed application and experimental evaluation

### 3.1 Testbed and application

- Host Mac: model/chip, physical RAM, macOS, UTM backend/version: [TBD].
- Each VM: Ubuntu version/architecture, vCPU/RAM/disk, NIC mode/IP: [TBD].
- Docker/Compose/iperf versions and image IDs on A/B: [TBD].
- Application: synthetic sensor data service on B, analytical processor on A; describe count=256 and mean result.
- Insert architecture diagram and evidence proving the two distinct VMs.

### 3.2 Communication configurations

Describe port mapping, attachable overlay, encrypted overlay; commands/configuration and network path. Explicitly distinguish two mechanisms from three evaluated configurations. Explain that Compose containers use a Swarm-managed attachable network; they are not Swarm services.

### 3.3 Measurement protocol

Describe HTTP latency definition, iperf TCP/UDP parameters, 120s stability window, 3 repeated runs, idle/busy sampling on both nodes, monitoring disabled, alternating method order, shared-host limitation.

### 3.4 Results

Insert the complete comparison and resource tables from `03-do-hieu-nang.md`, using measured values with units and variability. Include raw data filenames, not screenshots alone.

### 3.5 Discussion

Which scenario favors each configuration? Discuss performance, configuration effort, security, dependencies and the limits of two VMs sharing one Mac. Separate observed results from expectations based on documentation.

## Task 4 — Security evaluation

- Threat model: own lab only, synthetic HTTP data, attacker/test client inside A's container.
- Analyze exposed ports, default bridge, overlay and MACVLAN, including sniffing/ARP/misconfiguration assumptions.
- Test: same Nmap source and destination host, same ports, before direct / after overlay with removed publication.
- Insert table: method, scanned target/ports, observed state, application check, interpretation.
- Include firewall/TLS/access-control recommendations and limits; do not claim encryption authenticates application users.

## Task 5 — Monitoring and observability

- Prometheus scraping and Grafana provisioning diagram/configuration.
- At least two data types: request latency and request rate; optionally error rate and response byte rate.
- Incident timeline: baseline → 500ms injected upstream delay → recovery.
- Screenshots with readable axes/units/captions and actual timestamps.
- Explain how monitoring detected the symptom and how controlled intervention/logs identified the cause.

## Task 6 — Reflection, 300–400 words

Write after doing the lab. Suggested allocation: 100–120 words on key networking concept, 100–140 on a real challenge and solution, 100–140 on career relevance. These are writing prompts, not fabricated experience.

## Evidence checklist before exporting the final PDF

- [ ] Task 1–6 all present; no TBD or invented measurement.
- [ ] Two Ubuntu VMs shown with distinct hostnames/IPs, containers distributed A/B.
- [ ] Port mapping and overlay both demonstrated; encryption variant documented accurately.
- [ ] Latency, throughput, packet loss, stability, resource overhead all measured and compared.
- [ ] Test conditions, repeat count and variability stated.
- [ ] At least one hands-on security test with evidence and scoped conclusion.
- [ ] At least two monitoring data types, one detected issue, readable screenshots.
- [ ] Architecture diagram, tables, captions and references present.
- [ ] No join tokens, private keys, passwords or personal data in screenshots.
- [ ] Final PDF opens correctly, tables do not overflow, reflection word count checked.

**Required submission according to the provided exercise:** final PDF. Source/scripts/raw measurements are supporting reproducibility materials; submit them additionally only if the lecturer/LMS requests them. Suggested filename: `GroupXX_Docker_Networking_Report.pdf` unless a separate naming rule exists.
