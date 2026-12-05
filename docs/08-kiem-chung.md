# Trạng thái kiểm chứng của bộ setup

## Đã kiểm tra ở môi trường soạn bộ lab

- Parse cả 6 tổ hợp Compose (A/B × direct/overlay/encrypted) bằng Docker Compose CLI.
- Xác nhận overlay overrides xóa host port mappings của data/iperf; processor/Grafana/Prometheus bind loopback.
- Kiểm tra cú pháp Bash/Python và cấu trúc JSON dashboard.
- Kiểm thử logic handler ứng dụng bằng request/response trong bộ nhớ: 256 readings, tính summary, lỗi upstream, delay, counters không đếm health/metrics.
- Kiểm thử summary parser giữ lỗi HTTP và số liệu thiếu, không thay bằng giá trị 0.

## Chưa xác minh thực nghiệm

- Build/pull Docker images và readiness trên hai Ubuntu UTM.
- Join Swarm, VXLAN và ESP thực sự chạy giữa hai VM.
- Benchmark, resource overhead, security scan và dashboard hiển thị số liệu thật.

Lý do: Docker daemon không hoạt động trong môi trường chuẩn bị; môi trường cũng không cho mở local socket. Bài test HTTP integration thực có trong `tests/test_lab.py` nhưng bị skip tại đây. Không coi các kiểm tra cấu hình là kết quả benchmark.

## Nhóm chạy sau khi chuyển sang Ubuntu

```bash
python3 -m unittest discover -s tests -v
```

Trong Ubuntu bình thường, test socket phải chạy và pass, không bị skip. Sau đó chạy app qua `lab.sh check` ở từng mode. Unit/integration test local vẫn không thay thế xác minh liên-VM. Chỉ ghi “deployed successfully” vào report sau khi các bước thực nghiệm hoàn tất.
