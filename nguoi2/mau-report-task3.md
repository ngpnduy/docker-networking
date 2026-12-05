# Mẫu report Task 3 — bản đồ kết quả cần thu

*Docker Networking Lab · Người 2 (có phần Người 1) · văn bản đầy đủ để chép vào report: `nguoi2/task3-draft.md`*

Tài liệu gồm ba phần:

- **Phần A:** danh sách mọi kết quả cần thu, kèm mã (E = bằng chứng/số liệu, F = hình, T = bảng). Mỗi mục ghi rõ lấy ở file nào, bằng lệnh gì, ai thu, đặt vào mục nào của report.
- **Phần B:** khung report tiếng Anh. Mỗi ô `[E5 …]` là chỗ dán kết quả có mã tương ứng.
- **Phần C:** checklist trước khi giao cho Người 4.

Không điền số ước lượng. Ô nào chưa đo được thì để trống và ghi lý do.

## Phần A — Danh sách kết quả cần thu

### A1. Testbed và ứng dụng (mục 3.1 — Duy thu, bạn kiểm tra)

| Mã | Cần thu | Định dạng | Lấy ở đâu / lệnh | Ai | Đặt vào |
|---|---|---|---|---|---|
| E1 | Máy chủ: model Mac, chip, RAM, macOS, phiên bản UTM | Chữ | Apple menu → About This Mac; UTM → About | Duy | 3.1, Table 3.1 |
| E2 | Mỗi VM: Ubuntu version, kiến trúc, vCPU, RAM, disk, kiểu mạng UTM, IP, hostname | Chữ/số | `results/env-<hostname>-*.txt` (`uname -a`, `lscpu`, `free -h`, `ip -br address`) + cài đặt UTM | Duy | 3.1, Table 3.1 |
| E3 | Docker Engine, Compose, iperf3 version; image ID | Chữ | `env-*.txt`; `docker-version.txt`, `iperf-version.txt`, `image.json` trong một thư mục benchmark | Duy | 3.1, Table 3.1 |
| F1 | Sơ đồ kiến trúc: 2 VM, container mỗi VM, các đường giao tiếp | Hình | Vẽ lại từ sơ đồ mermaid trong `README.md` | Duy | 3.1, Figure 3.1 |
| F2 | Ảnh 2 cửa sổ VM khác hostname/IP, `docker ps` trên mỗi VM | Ảnh | Chụp ở giai đoạn 2 | Duy | 3.1, Figure 3.2 |
| E4 | JSON `/summary` ở direct: `count: 256`, `mean_temperature`, `source` = IP của B | JSON | Output `lab.sh check direct` | Duy + bạn | 3.1 / 3.2 |

### A2. Cấu hình giao tiếp (mục 3.2 — overlay/encrypted do bạn thu)

| Mã | Cần thu | Định dạng | Lấy ở đâu / lệnh | Ai | Đặt vào |
|---|---|---|---|---|---|
| E5 | 2 node `Ready`; A = Leader, B = worker | Output lệnh | `docker node ls`; phần "Swarm membership" trong `check-a-*/check.txt` | Bạn | 3.2 Overlay |
| E6 | Network: driver overlay, attachable, chỉ `dn-encrypted` có option `encrypted`; subnet | Output lệnh | Phần "Network" trong `check-a-overlay-*` và `check-a-encrypted-*` | Bạn | 3.2 |
| E7 | DNS: `data` và `iperf` phân giải ra IP overlay (10.0.x.y) | IP | Phần "Service discovery" trong `check-a-*` | Bạn | 3.2 Overlay |
| E8 | MTU interface overlay trong container (thường 1450) | Số | Phần "MTU" trong `check-a-*` | Bạn | 3.2, 3.3, 3.5 |
| E9 | B không publish port ở overlay và encrypted | Output lệnh | `check-b-overlay-*`, `check-b-encrypted-*` (dòng "publishes no host ports") | Duy chạy, bạn lưu | 3.2 |
| E10 | Số gói trên dây khi gửi 20 request: overlay → VXLAN = N, ESP = 0; encrypted → ESP = N, VXLAN = 0 | Số gói | Dòng "Packets seen" trong `check-a-*` (chạy với `--capture`) | Bạn | 3.2 Encrypted |
| E11 | Số IPsec SA trên A ở encrypted | Số | Dòng "IPsec security associations" trong `check-a-encrypted-*` | Bạn | 3.2 Encrypted |
| F3 | Ảnh `check.txt` của A ở encrypted (DNS + count=256 + ESP) | Ảnh | Chụp terminal | Bạn | 3.2, Figure 3.3 |
| F4 | Sơ đồ đường đi overlay: processor (A) → DNS `data` → VXLAN UDP/4789 (encrypted: trong ESP) → data (B) | Hình | Tự vẽ | Bạn | 3.2, Figure 3.4 |

### A3. Phương pháp đo (mục 3.3)

| Mã | Cần thu | Định dạng | Lấy ở đâu | Ai | Đặt vào |
|---|---|---|---|---|---|
| E12 | Danh sách 9 lượt + lượt đo lại (nếu có), giờ UTC, ghi chú điều kiện máy | Bảng | `nguoi2/nhat-ky-do.md` | Bạn | 3.3, Phụ lục |
| E13 | Tham số đo: 100 GET; iperf `-t 20 -O 2 -P 1`; UDP 10M/50M, 1200 byte; stability 120 s / 1 s / timeout 3 s; idle 30 s | Chữ | Có sẵn trong `scripts/benchmark.sh`; chỉ cần ghi đúng | Bạn | 3.3, Table 3.2 |

### A4. Kết quả (mục 3.4 — sinh tự động từ `compare-modes.py`)

| Mã | Cần thu | Định dạng | Lấy ở đâu | Ai | Đặt vào |
|---|---|---|---|---|---|
| T1 | Bảng chính 5 nhóm metric × 3 cấu hình (mean ± SD) | Bảng | "Table A" trong `results-all/task3-comparison.md` | Bạn | 3.4, Table 3.3 |
| T2 | Resource theo node: VM CPU idle/busy A và B; CPU/RAM container processor, data, iperf | Bảng | "Table C" | Bạn | 3.4, Table 3.4 |
| T3 | % thay đổi so với port mapping, dấu `≈` | Bảng | "Table D" | Bạn | 3.4, Table 3.5 |
| T4 | Số liệu phụ: latency `/summary`, UDP jitter, UDP thực nhận, stability p95 | Bảng | "Table B" | Bạn | 3.4 (hoặc Phụ lục) |
| T5 | Giá trị từng lượt + tên thư mục raw | Bảng | "Appendix — per-run values" | Bạn | Phụ lục |
| F5 | *(Tùy chọn)* Biểu đồ cột TCP throughput và p50 theo cấu hình, có thanh SD | Hình | Vẽ từ `task3-per-run.csv` bằng Sheets/Excel | Bạn | 3.4, Figure 3.5 |
| E14 | Mục "Checks" đã xử lý hết | Ghi chú | Cuối `task3-comparison.md` | Bạn | Không đưa vào report; để kiểm tra |

### A5. Thảo luận (mục 3.5)

| Mã | Cần thu | Lấy ở đâu | Ai | Đặt vào |
|---|---|---|---|---|
| E15 | Metric có SD lớn nhất và nguyên nhân có thể (Mac nóng, swap, app nền) | T1 + nhật ký | Bạn | 3.5 Sources of error |
| E16 | Cấu hình nào tốt hơn ở latency / throughput / CPU, và chênh lệch có vượt dao động hay không | T3 (có hay không có `≈`) | Bạn | 3.5 Recommendation |
| E17 | 2–3 ý về điều học được và khó khăn đã xử lý | Trải nghiệm thật trong buổi lab | Bạn + Duy | Task 6 (gửi Người 4) |

## Phần B — Khung report (tiếng Anh)

*Ô có dạng `[mã — mô tả]` là chỗ dán kết quả từ Phần A. Câu chữ đầy đủ có trong `task3-draft.md`; ở đây chỉ giữ khung để thấy kết quả nằm ở đâu.*

### 3.1 Testbed and application *(Duy)*

Both nodes are Ubuntu virtual machines in UTM on one Mac: [E1 — Mac model, chip, RAM, macOS, UTM version].

**Table 3.1 — Testbed**

| Item | VM A (dn-a) | VM B (dn-b) |
|---|---|---|
| Ubuntu / architecture | [E2] | [E2] |
| vCPU / RAM / disk | [E2] | [E2] |
| Network mode / IP | [E2] | [E2] |
| Docker Engine / Compose | [E3] | [E3] |
| iperf3 / image ID | [E3] | [E3] |
| Containers | processor (+ Prometheus, Grafana for Task 5) | data, iperf |

The application is a synthetic sensor-analytics service: the data container on B serves 256 readings at `/readings`, and the processor on A fetches them and returns their mean. A sample response is [E4 — `/summary` JSON with count = 256].

[F1 — Figure 3.1: Architecture diagram]
[F2 — Figure 3.2: Two VMs with distinct hostnames/IPs and their containers]

### 3.2 Communication configurations

**Port mapping (direct).** *(Duy — 3–4 sentences: B publishes 8080/TCP and 5201/TCP+UDP; A calls `http://B_IP:8080`; plain HTTP.)*

**Overlay network.** *(Bạn.)* A Swarm with A as manager and B as worker [E5 — `docker node ls`] provides an attachable overlay network [E6 — network inspect]. B publishes no ports in this mode [E9]. The processor reaches `data:8000` through Docker DNS [E7 — resolved overlay IPs]; frames are carried in VXLAN over UDP 4789 [E10 — VXLAN count, ESP = 0], and the overlay interface MTU is [E8] bytes.

[F4 — Figure 3.4: Overlay data path]

**Encrypted overlay.** *(Bạn.)* Same network created with `--opt encrypted`. On the wire we observed [E10 — ESP count, VXLAN = 0] and [E11 — number of IPsec SAs], confirming that application traffic between the nodes was encrypted.

[F3 — Figure 3.3: Overlay check output in encrypted mode]

### 3.3 Measurement protocol *(Bạn)*

Three runs per configuration in a rotating order [E12 — run log], monitoring stopped, no other tests running.

**Table 3.2 — Measurement parameters** [E13]

| Metric group | Method | Reported as |
|---|---|---|
| Latency | 100 HTTP GET `/readings`, A → B | p50 / p95 (ms) |
| Throughput | iperf3 TCP, 20 s, 1 stream, both directions | receiver Mbit/s |
| Packet loss | iperf3 UDP 10 and 50 Mbit/s, 1200-byte datagrams | receiver loss (%) |
| Stability | 1 request/s for 120 s, 3 s timeout | success %, worst failure streak |
| Resource overhead | vmstat + docker stats on A and B, idle vs busy | VM CPU busy − idle (pp), container CPU/RAM |

### 3.4 Results *(Bạn)*

**Table 3.3 — Comparison of configurations (mean ± SD, 3 runs)** [T1 — paste Table A]

| Configuration | HTTP p50 / p95 (ms) | TCP A→B / B→A (Mbit/s) | UDP loss 10 / 50 (%) | Success (%) / worst streak | VM CPU Δ A / B (pp) |
|---|---|---|---|---|---|
| Port mapping | [T1] | [T1] | [T1] | [T1] | [T1] |
| Overlay | [T1] | [T1] | [T1] | [T1] | [T1] |
| Encrypted overlay | [T1] | [T1] | [T1] | [T1] | [T1] |

**Table 3.4 — Resource usage per node** [T2 — paste Table C]

**Table 3.5 — Change relative to port mapping** [T3 — paste Table D; caption explains `≈`]

[F5 — Figure 3.5 (optional): TCP throughput and p50 latency per configuration]

Observations, one or two sentences each, with numbers from the tables:

1. Latency: [T1 p50 of the three configurations] → [T3 % change, ≈ or not].
2. Throughput: [T1 TCP A→B and B→A] → [T3].
3. Packet loss: [T1 UDP loss at 10 and 50 Mbit/s] (+ any UDP warning from E14).
4. Stability: [T1 success %, worst streak] over [T4 total attempts].
5. Resource overhead: [T1 VM CPU Δ on A and B] vs [T2 container CPU] → extra work happens in the kernel (VXLAN/IPsec).

### 3.5 Discussion *(Bạn)*

- **Why the configurations differ:** port mapping = no tunnel; overlay = VXLAN encapsulation + MTU [E8]; encrypted = additional IPsec ESP. Separate *expected* (documentation) from *observed* [T3].
- **Sources of error:** [E15 — largest SD and recorded cause]; n = 3; HTTP latency includes TCP setup and app time; busy windows mix workloads; two VMs share one Mac.
- **Recommendation by scenario:** small/fixed endpoint → port mapping; multi-host service discovery → overlay; untrusted network between hosts → encrypted overlay; justify each with [E16].
- **Limitations:** one Mac; two mechanisms (the encrypted overlay is a variant of the overlay); Compose containers rather than Swarm services; synthetic data, single TCP stream.

### Appendix — Raw data

[T5 — per-run table with folder names] · [E12 — run log] · list of `check-*` folders.

## Phần C — Checklist trước khi giao Người 4

- [ ] Đủ 9 lượt hợp lệ (3 direct, 3 overlay, 3 encrypted); lượt đo lại đã được ghi rõ.
- [ ] 36 cửa sổ resource (9 lượt × A/B × idle/busy); không ô resource nào N/A ngoài ý muốn.
- [ ] Mục "Checks" trong `task3-comparison.md` không còn cảnh báo chưa giải thích.
- [ ] 4 file `check.txt` đều 0 FAIL; E10 khớp kỳ vọng (overlay → VXLAN; encrypted → ESP).
- [ ] Mọi bảng có đơn vị, ghi "mean ± SD, n = 3"; cột p95 ghi "mean of per-run p95".
- [ ] Nhận xét dùng đúng chữ: có `≈` thì viết "not clearly distinguishable"; không viết "packet loss" cho lỗi HTTP.
- [ ] Hình F2–F5 có số thứ tự, caption và được nhắc trong văn bản; không lộ join token, mật khẩu, IP công cộng.
- [ ] Thống nhất với Duy tên ba cấu hình (Port mapping / Overlay / Encrypted overlay) và số liệu mục 3.1.
- [ ] Gửi Người 4: đoạn report, các bảng, ảnh, `results-all/` (zip), nhật ký, 2–3 ý reflection.
