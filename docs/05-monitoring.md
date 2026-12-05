# Task 5 — Prometheus + Grafana và lỗi có thể tái hiện

## 1. Bật hệ thống

Đưa A/B về cùng `direct` hoặc `overlay`, chọn một mode cho cả phiên và ghi lại. Ví dụ direct:

```bash
# B
bash scripts/lab.sh b-up direct
# A
bash scripts/lab.sh a-up direct
bash scripts/lab.sh check direct
bash scripts/lab.sh monitor-up direct
```

Trên Mac mở SSH tunnel như hướng dẫn UTM, rồi `http://localhost:3000`. Username `admin`, password lấy từ `.env` trên A. Dashboard **Docker Networking Lab** và datasource được nạp tự động. Mật khẩu env chỉ tạo admin khi volume Grafana mới; nếu đổi `.env` sau đó, phải đổi password trong Grafana, không xóa volume đang chứa kết quả tùy tiện.

Prometheus `http://localhost:9090/targets` cần target `processor:8000` UP. Bộ này đo **application traffic/latency** bằng `/metrics`, không giả định cAdvisor đọc được host macOS. CPU/RAM của Task 3 được đo riêng trên Linux VMs bằng Docker stats + vmstat.

## 2. Hai loại dữ liệu bắt buộc và thêm dữ liệu hỗ trợ

| Panel | Ý nghĩa |
|---|---|
| HTTP transaction p95 | p95 thời gian xử lý `/summary` bao gồm gọi B, suy ra từ histogram; đơn vị s |
| Processed requests / second | Tốc độ request app xử lý, req/s |
| Failed requests / second | Số lỗi app trả mỗi giây, hỗ trợ phát hiện upstream down |
| Application response bytes / second | Số byte response app A trả; không phải toàn bộ traffic NIC hoặc throughput iperf |

Metric `/metrics` và `/health` không được cộng vào request counters. Histogram p95 có sai số do bucket; không kỳ vọng trùng tuyệt đối p95 tính trực tiếp từ CSV. Đồ thị `rate[1m]` cần khoảng một phút data; thay đổi không xuất hiện tức thì.

## 3. Kịch bản baseline → delay → recovery (6 phút)

Trên A, tạo tải liên tục:

```bash
bash scripts/monitor-load.sh direct 360
```

Kịch bản là closed-loop client: mục tiêu mỗi 0,2 giây một request, nhưng không tạo request mới khi request trước chưa xong. Khi latency tăng, RPS giảm; đây là hành vi của load generator, không phải một phép xác định throughput tối đa.

| Khoảng thời gian | Thao tác B | Quan sát cần ghi |
|---|---|---|
| 0–120s | Không chèn delay | Baseline latency và RPS |
| 120–240s | `bash scripts/lab.sh delay-on direct` | B thêm 500ms cho mỗi request readings; p95 tăng, RPS giảm |
| 240–360s | `bash scripts/lab.sh delay-off direct` | Latency/RPS hồi phục sau cửa sổ rate |

Tại mỗi thao tác, ghi UTC bằng `date -u +%FT%TZ` vào `results/incident-timeline.md`. Nhóm phải thay thời gian dự kiến bằng timestamp thật. Chụp dashboard sau khi đủ cả ba giai đoạn, chỉnh time range bao phủ toàn bộ. Chụp thêm target UP nếu cần.

Nếu lỗi bất ngờ làm test dừng, luôn chạy `delay-off` trên B để dọn trạng thái. Không đo Task 3 khi file `/tmp/delay-ms` còn tồn tại. Recreate data container cũng xóa file tmpfs này nhưng thao tác explicit dễ kiểm chứng hơn.

## 4. Kết luận đúng phạm vi

Ví dụ **khung trình bày, phải điền số thật**:

> At [UTC], we injected a 500 ms delay in the data service. The dashboard showed request p95 increasing from [X] to [Y] s and the closed-loop request rate decreasing from [A] to [B] req/s. After removing the delay at [UTC], both metrics approached baseline. Container logs and the controlled intervention localized the slowdown to the upstream service. This was an intentionally injected incident, not evidence of spontaneous packet loss.

Hai đồ thị giúp phát hiện triệu chứng; nguồn gốc lỗi được xác nhận nhờ timeline/logs/thao tác có kiểm soát. Không tự kết luận “lỗi network” chỉ vì latency tăng.

## 5. Bàn giao

- Ảnh toàn dashboard có legend, time axis, đơn vị, cả ba giai đoạn; không chụp mật khẩu.
- Timeline, CSV `monitor-load`, log `docker compose -f compose.a.yml logs processor` và B data trong khoảng thử.
- Giải thích từng metric, hiện tượng phát hiện, cách khắc phục và giới hạn.
- Dừng monitoring trước phiên benchmark tiếp theo: `bash scripts/lab.sh monitor-stop direct`.
