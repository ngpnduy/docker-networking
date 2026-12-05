# Nguồn chính thức và xử lý lỗi

Các tài liệu được đối chiếu ngày 05/12/2026; version phần mềm thực tế phải ghi khi chạy lab.

| Nguồn | Dùng cho |
|---|---|
| https://docs.getutm.app/preferences/macos/ | Regenerate MAC addresses on clone |
| https://docs.getutm.app/settings-qemu/devices/network/network/ | QEMU Shared Network, MAC và network modes |
| https://docs.getutm.app/settings-apple/devices/network/ | Apple virtualization networking |
| https://www.freedesktop.org/software/systemd/man/latest/machine-id.html | Machine ID và clone |
| https://docs.docker.com/engine/install/ubuntu/ | Cài Docker Engine chính thức |
| https://docs.docker.com/engine/network/drivers/overlay/ | Attachable overlay, encrypted option |
| https://docs.docker.com/engine/swarm/swarm-tutorial/ | Port Swarm và ESP protocol 50 |
| https://docs.docker.com/engine/network/port-publishing/ | Port mapping và binding |
| https://docs.docker.com/engine/network/packet-filtering-firewalls/ | Docker firewall chains và tương tác với UFW |
| https://docs.docker.com/engine/network/drivers/bridge/ | User-defined bridge so với default bridge |
| https://docs.docker.com/engine/network/drivers/macvlan/ | MACVLAN và giới hạn nền tảng |
| https://software.es.net/iperf/invoking.html | Tham số TCP/UDP, JSON, bandwidth, reverse, omit |
| https://prometheus.io/docs/prometheus/latest/getting_started/ | Scrape endpoints và cấu hình Prometheus |
| https://grafana.com/docs/grafana/latest/administration/provisioning/ | Provision datasource và dashboard |

## Chẩn đoán theo tầng

| Triệu chứng | Kiểm tra và xử lý |
|---|---|
| Hai VM cùng IP hoặc chập chờn | So MAC trong UTM, machine-id, DHCP/static IP; sửa clone identity rồi reboot |
| Có Internet nhưng VM không thấy nhau | Kiểm tra Shared Network, subnet, route và firewall; Emulated VLAN riêng không phải mạng chung |
| Docker permission denied | Đăng nhập lại sau usermod; `id -nG` cần có docker; kiểm tra daemon |
| Compose không hiểu `!reset` | Nâng Compose plugin từ repository Docker; không xóa cú pháp rồi vô tình giữ published ports |
| `network ... external ... could not be found` ở worker | A đã tạo attachable network? B đã join? Xem `docker logs dn-anchor-overlay`, node readiness và các port Swarm; anchor giữ attachment trước Compose |
| Direct `/health` được, `/summary` hỏng | `DATA_URL`, IP B, 8080, app B; `/health` không kiểm chứng upstream |
| Overlay DNS resolve nhưng HTTP timeout | Hai đầu cùng network? UDP4789/TCP+UDP7946? MTU? Firewall? Xem inspect/logs |
| Chỉ encrypted lỗi | ESP protocol50 giữa VM, MTU, firewall/kernel; không gọi đây là benchmark loss nếu chưa kết nối thành công |
| iperf TCP được, UDP timeout/loss cao | Direct cần publish cả TCP và UDP5201; UDP control vẫn dùng TCP; offered rate có vượt khả năng VM? |
| iperf server busy | Có người khác đang benchmark; chỉ một phép đo mỗi lần |
| HTTP luôn chậm sau Task5 | `bash scripts/lab.sh delay-off <mode>` trên B; kiểm tra host load |
| Grafana No data | Load đang chạy? Target UP? Chờ ít nhất 1 phút; datasource UID và time range đúng? |
| Mac không mở được localhost3000 | Cần SSH tunnel tới A; port loopback nằm trong VM; nếu Mac port bị chiếm chọn local port khác |
| CPU/RAM thay đổi nhiều giữa các lượt | Host memory pressure/swap, app nền, images đang tải, monitor chưa dừng; giữ dữ liệu và chạy lại có ghi lý do |

Không sửa lỗi bằng cách tắt toàn bộ firewall, mở Docker daemon ra Internet hoặc xóa dữ liệu Docker của VM gốc.
