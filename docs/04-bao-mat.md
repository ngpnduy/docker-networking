# Task 4 — scan có đối chứng và phân tích rủi ro

Chỉ thử trên hai VM lab của nhóm, dữ liệu giả, không scan mạng trường hay thiết bị khác. Test bắt buộc là **scan port từ một container**, không cần thực hiện ARP poisoning.

## 1. Trước khi giảm bề mặt truy cập

Người 1/2 đưa B và A về direct. Không chạy benchmark cùng lúc.

Trên A:

```bash
bash scripts/security-scan.sh direct
```

Nmap chạy **trong processor container**, TCP connect scan `-sT -Pn`, chỉ hai cổng 8080 và 5201 của B. Lưu output và chụp ảnh gồm hostname + command. Script còn gọi `/summary` để chứng minh hệ thống hoạt động.

Expected hypothesis: direct cho thấy 8080/5201 open nếu service đang chạy và firewall cho phép. Đây chưa phải kết quả quan sát; điền output thật. “Open” chứng minh có thể kết nối, **không** tự chứng minh khai thác được lỗ hổng.

## 2. Sau khi bỏ port mapping

Chuyển B rồi A sang overlay:

```bash
# B
bash scripts/lab.sh b-up overlay
# A
bash scripts/lab.sh a-up overlay
bash scripts/security-scan.sh overlay
```

Scan vẫn nhắm **IP VM B**, cùng hai cổng như trước. Kỳ vọng chúng không còn open vì compose override đã bỏ publish, trong khi `/summary` vẫn thành công qua overlay `data:8000`.

Lưu hai loại bằng chứng cùng nhau: negative check từ đường host port và positive check từ app. Nếu sau scan `/summary` cũng hỏng thì chưa chứng minh một biện pháp bảo vệ hoạt động đúng: có thể chỉ là bạn đã làm service chết.

```bash
# Trên B: kiểm tra thực tế không còn HostPort cho data/iperf
docker ps --format 'table {{.Names}}\t{{.Ports}}'
```

`closed` và `filtered` có ý nghĩa khác nhau: dùng trạng thái quan sát được. Không đoán `filtered` là “đã an toàn tuyệt đối”. Swarm management/data-plane ports vẫn tồn tại giữa các node.

## 3. Bảng rủi ro để bổ sung report lý thuyết

| Vấn đề | Điều kiện / tác động | Biện pháp và giới hạn |
|---|---|---|
| Publish `0.0.0.0` | Service nghe trên các interface được phép; trong direct lab HTTP không auth | Lab chỉ chứa dữ liệu giả; bỏ publish cho service nội bộ; TLS/auth cho API cần expose; hạn chế nguồn qua firewall đúng chain |
| Default bridge | Container cùng network có thể truy cập nhau; default bridge thiếu DNS service discovery như user-defined bridge | Dùng user-defined networks và phân đoạn; không suy ra mọi bridge mặc định “không có cách ly” |
| Overlay mặc định | Data plane VXLAN không tự mã hóa application payload | `--opt encrypted` cho data plane; chặn UDP 4789 từ bên ngoài trusted nodes; phân biệt với TLS control plane |
| Overlay attachable | Principal có quyền Docker có thể attach container vào mạng | Giới hạn quyền Docker; attachment không phải app authentication; không đưa Docker socket vào container |
| MACVLAN | Container xuất hiện trực tiếp trên L2; phải quản lý IP/MAC, tránh IP conflict và quyền mạng quá rộng | VLAN/switch policy/segmentation; IPAM; phân tích lý thuyết vì không triển khai MACVLAN trong phép đo này |
| ARP spoofing/sniffing | Cần vị trí, quyền và khả năng quan sát/tiêm traffic phù hợp trên segment | TLS/crypto và L2 controls; không khẳng định container bất kỳ tự thấy toàn bộ traffic trên switched network |
| Clone VM | Trùng IP/MAC/machine-id, SSH host keys hoặc trạng thái Swarm | Sửa identity trước khi join, tạo key riêng; không clone node đang hoạt động rồi coi là node mới |
| Misconfiguration/credentials | Publish dashboard, lộ join token, mật khẩu trong screenshot | Dashboard bind localhost + SSH tunnel; giấu token/password; Docker access tương đương root |

Docker có thể đặt iptables/nftables rules riêng cho published traffic. Một rule UFW trên INPUT chưa chắc chặn FORWARD/NAT; nếu thực hiện firewall test phải kiểm chứng từ nguồn truy cập thực tế, không chỉ chụp màn hình rule.

## 4. Tùy chọn: capture để minh họa encryption

Không bắt buộc để đáp ứng Task 4 vì scan đã đủ. Nếu còn thời gian, capture trên **NIC underlay của VM** (tìm bằng `ip route get <peer-IP>`), không dùng `any` nếu muốn phân biệt plaintext và ciphertext.

```bash
# B, thay NIC và IP A. Ctrl+C sau khi A gọi /summary vài lần.
sudo tcpdump -ni NIC -s 0 -w /tmp/direct.pcap 'host A_IP and tcp port 8080'
sudo tcpdump -ni NIC -s 0 -w /tmp/overlay.pcap 'host A_IP and udp port 4789'
sudo tcpdump -ni NIC -s 0 -w /tmp/encrypted.pcap 'host A_IP and (ip proto 50 or udp port 4789)'
```

Chạy mỗi lệnh ở mode tương ứng, từng lần riêng; chuyển file vào `results/` và đổi ownership để copy được. Mở pcap bằng Wireshark trên Mac. NIC plaintext phía trong container vẫn có thể thấy HTTP ngay cả khi đường liên-node đã được mã hóa — phải nêu rõ điểm capture.

## 5. Viết kết quả

Ghi: mục tiêu → nguồn/đích → lệnh → before/after output → app còn hoạt động → kết luận hẹp → hạn chế. Không khẳng định “overlay ngăn mọi attacker”; test chỉ chứng minh đã thu hẹp host ports ở hai cổng được kiểm tra.
