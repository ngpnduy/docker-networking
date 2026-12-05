# Task 3 — quy trình đo có thể lặp lại

## 1. Cố định điều kiện

- Cùng hai VM, số vCPU/RAM, image code, payload 256 readings, hướng A→B và phiên bản iperf. Record `uname -a`, `lscpu`, `free -h`, `docker version`, `docker compose version`, `ip -br address`, `ip route` trên cả hai.
- Hai VM trên cùng Mac: đóng ứng dụng nặng, cắm sạc, tránh host sleep; theo dõi macOS Memory Pressure để biết có swap. Giữ cùng resource allocation. Không dùng kết quả chạy khi host thiếu RAM hoặc đang tải image để so sánh.
- Build và pull images xong trước. Không chạy security scan, packet capture, monitoring hay load khác trong phiên đo. Chạy `bash scripts/lab.sh monitor-stop <mode>` trên A nếu đã bật monitoring.
- Mọi method dùng một TCP stream, cùng thời lượng/UDP rate/payload. UDP loss chỉ so sánh khi **cùng offered rate**.
- Đợi `/summary` thành công rồi warm up; script có 10 request warmup. Không bỏ các lần lỗi một cách im lặng: ghi nguyên nhân và giữ raw output.

## 2. Các metric thực sự có nghĩa gì?

| Nhóm đề yêu cầu | Cách đo | Diễn giải / đơn vị |
|---|---|---|
| Latency | 100 GET trực tiếp từ container A tới `/readings` B; thêm 100 GET `/summary` | p50, p95 HTTP transaction latency, ms; mỗi GET mở kết nối mới, gồm TCP setup + app processing; không gọi là ICMP RTT |
| Throughput | `iperf3 -t 20 -O 2 -P 1 -J`, forward và reverse | Receiver TCP goodput, Mbit/s; bỏ 2 giây đầu, 20 giây đo; iperf container trên B, client trong processor A |
| Packet loss | `iperf3 -u -b 10M/50M -l 1200 -t 20 -J` | Tỷ lệ UDP datagram mất theo receiver; jitter ms lưu thêm; không suy ra mất gói IP vật lý/Internet từ phép đo VM |
| Stability | GET `/readings` lặp 120 giây, chu kỳ mục tiêu 1 giây, timeout 3 giây | Success %, p95, chuỗi lỗi liên tiếp dài nhất theo **số request**; gặp timeout thì tần số thực tế giảm |
| Resource overhead | `docker stats` + `vmstat` trên **cả A và B**, idle và busy | Docker CPU/RAM và CPU/memory toàn VM; phần kernel networking/IPsec không nhất thiết xuất hiện trong CPU container |

HTTP error rate không phải packet loss: TCP có thể retransmit làm request chậm mà vẫn thành công. Không lấy 1 − HTTP success % làm UDP loss. ICMP nếu ghi thêm chỉ là chẩn đoán underlay, không đại diện đường HTTP publish/overlay.

`iperf` là workload đo transport, không phải tốc độ xử lý business logic. Dùng ảnh `/summary` để chứng minh ứng dụng phân tán và bảng iperf để đánh giá mạng.

## 3. Một lượt đo

Ví dụ `direct r1`. Người 1 thao tác B, Người 2 thao tác A. Chạy `b-up` trước `a-up` như runbook. Trên A:

```bash
bash scripts/lab.sh check direct
bash scripts/lab.sh monitor-stop direct
```

Trong terminal riêng **trên mỗi VM**, lấy baseline idle khoảng 30 giây rồi Ctrl+C:

```bash
# A
bash scripts/resources.sh a direct-r1-idle
# B
bash scripts/resources.sh b direct-r1-idle
```

Sau đó khởi động sampler busy trên hai VM, giữ chạy:

```bash
# A, terminal 1
bash scripts/resources.sh a direct-r1-busy
# B, terminal riêng
bash scripts/resources.sh b direct-r1-busy
```

Trên A terminal 2:

```bash
bash scripts/benchmark.sh direct r1
```

Khi kết thúc, Ctrl+C hai sampler. Một lượt khoảng 4 phút cộng warmup/chuyển mode. Nếu script dừng do lỗi iperf, giữ thư mục lỗi, sửa nguyên nhân và chạy lại với nhãn khác như `r1-retry`; không điền kết quả thiếu bằng 0.

`summary.json` chứa p50/p95, TCP receive Mbps, UDP loss/jitter và stability. Dữ liệu gốc nằm bên cạnh, cho phép kiểm tra lại. Phiên bản image và container configuration được lưu ở A; lưu thông số B bằng lệnh riêng ở đầu buổi.

## 4. Thứ tự 3 lần lặp mỗi cấu hình

| Vòng | Thứ tự chạy |
|---|---|
| 1 | direct r1 → overlay r1 → encrypted r1 |
| 2 | overlay r2 → encrypted r2 → direct r2 |
| 3 | encrypted r3 → direct r3 → overlay r3 |

Mỗi bước: B đổi mode → A đổi mode → check → idle/busy resources → benchmark. Thứ tự luân phiên giảm thiên lệch do máy nóng/host load thay đổi. Giữ khoảng nghỉ tương tự giữa các lần. Nếu muốn kiểm tra ổn định lâu hơn, thêm một phiên 10 phút cho mỗi mode với cùng command `bench.py --duration 600 --interval 1` và ghi rõ tách khỏi phiên 120 giây.

## 5. Tổng hợp resource

`vmstat.txt` có dòng header và dòng đầu tính trung bình từ lúc boot; **bỏ sample số đầu tiên**. Lấy CPU busy = `us + sy`, ghi riêng `wa` và `st` nếu tăng; không coi iowait là CPU thực thi. Free/cache trong vmstat khác RSS của container.

Trong `docker-stats.jsonl`, các dòng timestamp chia mẫu; `CPUPerc` có 100% tương đương một CPU core, còn vmstat là phần trăm tổng năng lực VM. Không cộng/trộn hai loại phần trăm như cùng thang đo. Với bộ lab mỗi app giới hạn 1 CPU, nhưng VM còn chạy kernel, Docker daemon và Swarm.

Tính mean CPU và RAM cho container processor/data/iperf, cùng mean VM CPU busy ở idle và busy. Báo cáo **busy − idle** để ước lượng tải tăng; đây không phải chi phí mạng thuần vì gồm cả app và benchmark. So sánh chênh lệch giữa direct/overlay/encrypted khi giữ workload như nhau; không khẳng định chi phí crypto chỉ bằng CPU container.

Có thể dùng bảng bổ sung:

| Mode | A VM CPU idle/busy (%) | B VM CPU idle/busy (%) | A processor CPU / RAM | B data CPU / RAM | B iperf CPU / RAM |
|---|---|---|---|---|---|
| direct | TBD | TBD | TBD | TBD | TBD |
| overlay | TBD | TBD | TBD | TBD | TBD |
| encrypted | TBD | TBD | TBD | TBD | TBD |

Để đo CPU overhead riêng dưới cùng throughput, so sánh khoảng UDP 10M/50M có cùng offered load, hoặc thực hiện thêm phiên fixed-rate riêng. Trong TCP saturation, mode chậm hơn có thể xử lý ít byte hơn nên CPU thấp hơn không đồng nghĩa hiệu quả hơn. Ghi rõ resource của toàn lượt là mixed-workload average.

## 6. Bảng chính cho report

Script tự tạo bảng Markdown từ các lượt đã đo và resource logs:

```bash
python3 scripts/report-results.py results > results/performance-summary.md
```

Chạy ở A sẽ có performance cùng resource A. Copy các thư mục `resources-b-*` từ B vào cùng `results/` trên A hoặc gom cả hai về Mac rồi chạy script tại đó để bảng có đủ A+B. Script chỉ đọc dữ liệu, không cần Docker để tổng hợp. Nếu một nhãn bị đo hai lần, chuyển bản bị thay thế sang thư mục archive ngoài input trước; không xóa dữ liệu gốc.

Bảng gọn theo đúng 5 nhóm metric, bảng resource busy − idle và % chênh lệch so với direct: `python3 scripts/compare-modes.py results --csv results/task3-per-run.csv > results/task3-comparison.md` (xem `nguoi2/runbook-nguoi2.md`). Tag resource phải theo dạng `<mode>-r<n>-idle|busy`.

`N/A` nghĩa là thiếu phép đo. Bảng có ghi số lượt thật; cần đủ ba lượt hợp lệ mỗi mode trước khi nộp. Script cung cấp mean/SD từng cửa sổ idle/busy; nhóm tính chênh lệch tương ứng và diễn giải như mục 5, không lấy số CPU khác thang đo trừ nhau.

Điền **mean ± sample SD qua 3 lượt** cho metric liên tục; giữ raw từng lượt trong phụ lục. Với p95, ghi rõ “mean of per-run p95”, không gọi là p95 gộp của mọi sample. Với stability, có thể báo range qua ba lượt hoặc tổng số thành công/tổng attempts kèm thời lượng.

| Configuration | HTTP p50 / p95 (ms) | TCP A→B / B→A (Mbit/s) | UDP loss 10 / 50 Mbit/s (%) | Stability success / longest failure streak | Resource overhead A + B |
|---|---|---|---|---|---|
| Port mapping | TBD | TBD | TBD | TBD | TBD |
| Overlay | TBD | TBD | TBD | TBD | TBD |
| Encrypted overlay | TBD | TBD | TBD | TBD | TBD |

Đừng kết luận “encrypted chắc chắn chậm nhất” trước khi đo. Nếu khác biệt nằm trong dao động, nói chưa quan sát được chênh lệch rõ trong setup này. Nếu CPU saturation, có thể throughput bị giới hạn bởi iperf/app chứ không chỉ đường mạng.

## 7. Thảo luận chọn phương án

- Port mapping: ít bước, hợp lab nhỏ hoặc dịch vụ có endpoint cố định; cần quản lý IP/ports và bảo vệ HTTP bằng TLS/auth/firewall khi dùng thật.
- Overlay: service discovery và mạng logic đa Docker host, giảm nhu cầu publish từng service; cần Swarm, mở đúng traffic giữa node, chẩn đoán MTU/encapsulation.
- Encrypted overlay: hợp khi cần bảo vệ data plane giữa node; so sánh chi phí thật với yêu cầu bảo mật; không thay thế endpoint authorization hoặc TLS đầu cuối trong mọi mô hình đe dọa.

Đây là tiêu chí lựa chọn. Kết luận “tốt nhất” phải dựa vào số liệu, mức độ phức tạp và yêu cầu của scenario, không chỉ cột Mbps.
