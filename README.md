# Docker Networking — bộ thực hành Task 3–5

**Phương án đã chốt:** hai VM Ubuntu trong UTM trên **một Mac của Duy**. Docker Engine chạy trong từng Ubuntu; không cần Docker Desktop cho lab này. Bốn người dùng chung hệ thống, chạy phép đo lần lượt.

**Trạng thái:** đã chuẩn bị source, cấu hình, script và hướng dẫn. Chưa triển khai lên hai VM thật; chưa có kết quả benchmark, ảnh bảo mật hay dashboard thực nghiệm. Không dùng số liệu minh họa làm kết quả nộp.

## Bắt đầu ở đâu?

1. Đọc `docs/01-phan-cong.md` để biết người nào làm gì và bàn giao gì.
2. Duy/người 1 chuẩn bị VM theo `docs/02-utm-va-trien-khai.md`.
3. Người 1 và 2 chạy `docs/03-do-hieu-nang.md`.
4. Người 3 chạy `docs/04-bao-mat.md`.
5. Người 4 chạy `docs/05-monitoring.md`, ghép kết quả theo `docs/06-mau-report.md`.

## Ứng dụng

Ứng dụng **phân tích dữ liệu cảm biến giả lập**:

- VM A chạy container `processor`: nhận `/summary`, gọi dịch vụ B, tính nhiệt độ trung bình của 256 mẫu và trả JSON.
- VM B chạy container `data`: cung cấp `/readings` từ dữ liệu tổng hợp, không có dữ liệu cá nhân.
- `iperf` trên B chỉ phục vụ đo mạng; client chạy **bên trong container processor trên A**.
- Prometheus và Grafana trên A phục vụ Task 5, dừng trong phiên benchmark Task 3.

```mermaid
flowchart TD
  subgraph Mac["Một Mac chạy UTM"]
    subgraph A["Ubuntu A — dn-a"]
      P["Processor container"]
      M["Prometheus"]
      G["Grafana"]
      M -->|"scrape /metrics"| P
      G -->|"query"| M
    end
    subgraph B["Ubuntu B — dn-b"]
      D["Data container"]
      I["iperf server container"]
    end
    P -->|"HTTP: direct / overlay / encrypted"| D
    P -->|"TCP và UDP benchmark"| I
  end
```

## Các cấu hình so sánh

| Mã | Đường đi | Cổng ứng dụng publish trên B | Điểm cần quan sát |
|---|---|---|---|
| `direct` | Container A → IP VM B:8080 → container B qua port mapping | 8080/TCP, 5201/TCP+UDP | Baseline đơn giản; HTTP chưa mã hóa |
| `overlay` | Container A → DNS `data:8000` trong overlay VXLAN → B | Không | Kết nối đa host, service discovery, encapsulation |
| `encrypted` | Như overlay, thêm `--opt encrypted` | Không | Mã hóa data plane và chi phí tài nguyên |

Đây là **hai cơ chế giao tiếp (port mapping và overlay), đo ở ba cấu hình**. Overlay có mã hóa là một biến thể để khảo sát đánh đổi bảo mật/hiệu năng, không gọi nó là một cơ chế hoàn toàn độc lập. Đề chỉ nói “multiple methods”, không yêu cầu phải hiện thực mọi gợi ý; hai cơ chế đáp ứng cách hiểu thông thường đó. Bridge, Host, MACVLAN, v.v. vẫn phải phân tích đủ ở Task 2.

Swarm dùng để cung cấp overlay đa node; các container được chạy bằng Compose trên từng VM và gắn vào mạng `attachable`. Đây **không** phải bài triển khai Swarm services bằng `docker stack deploy`, và cũng không chứng minh tính sẵn sàng cao của cụm hai node.

## Các lệnh thường dùng — chạy trong Ubuntu

Sau khi đã cài Docker, sửa `.env`, init/join Swarm theo hướng dẫn:

```bash
# B chạy trước, chọn cùng một method trên cả hai VM
bash scripts/lab.sh b-up direct
# A
bash scripts/lab.sh a-up direct
bash scripts/lab.sh check direct
bash scripts/benchmark.sh direct r1
```

Đổi `direct` thành `overlay` hoặc `encrypted` ở **cả hai VM**. Đợi health check và request thực thành công rồi mới đo. Không cần sửa source.

## Những điểm phải ghi trung thực trong report

- Hai VM cùng Mac chia sẻ CPU, RAM và mạng ảo; không suy rộng kết quả thành hiệu năng của hai máy vật lý/Internet.
- HTTP latency bao gồm thời gian kết nối, truyền và xử lý ứng dụng; không phải độ trễ thuần của mạng.
- UDP loss lấy từ iperf receiver, không dùng tỷ lệ HTTP lỗi thay thế.
- Overlay mặc định không mã hóa application data; mã hóa Swarm control plane là chuyện khác.
- Lỗi Task 5 được chủ động chèn để kiểm chứng monitoring; không trình bày như một sự cố tự nhiên.

## Nội dung đã chuẩn bị

`app/`: ứng dụng, client HTTP và Docker image đa kiến trúc qua base image Python.

`compose*.yml`: A/B, overlay overrides, monitoring profiles. `scripts/`: cài Ubuntu, init Swarm, bật/tắt lab, benchmark, resource sampling, security scan, tổng hợp kết quả.

`scripts/overlay-check.sh` kiểm chứng overlay/encrypted trước khi đo (2 node, DNS, không publish port, VXLAN/ESP trên dây); `scripts/compare-modes.py` sinh bảng so sánh Task 3 từ raw data. Hướng dẫn và bản nháp của Người 2 ở `nguoi2/`.

`monitoring/`: Prometheus config, Grafana datasource và dashboard tự provision.

`docs/`: phân công, hướng dẫn UTM, runbook, biểu mẫu report và tài liệu tham khảo. `results/`: vị trí lưu dữ liệu thực nghiệm của nhóm; hiện trống.

Không tìm thấy report lý thuyết trong thư mục dự án khi chuẩn bị. Mẫu bổ sung được tổ chức theo Task 3–5 để ghép vào report hiện có; không thay thế phần lý thuyết của thành viên đã viết.
