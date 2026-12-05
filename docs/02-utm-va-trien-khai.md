# UTM: clone Ubuntu và triển khai

## 1. Chuẩn bị hai VM riêng

Giữ VM gốc nếu chứa công việc khác. Shutdown Ubuntu hoàn toàn trước khi clone trong UTM. Đặt tên hai bản lab là `dn-a` và `dn-b`; không cho hai VM dùng cùng một writable disk image.

- Apple Silicon: Ubuntu ARM64/aarch64 với virtualization; Intel: Ubuntu AMD64/x86_64. Không chuyển sang emulation khác kiến trúc để làm phép đo.
- Đề xuất mỗi VM 2 vCPU, 3–4 GiB RAM, 20 GiB virtual disk. Mac 8 GiB RAM dễ swap khi chạy cả hai và Grafana; cần giảm tải, dùng Ubuntu Server hoặc cân nhắc cấu hình khác. Giữ tài nguyên VM bằng nhau và ghi cấu hình thật vào report.
- Kiểm tra dung lượng ổ chứa các VM. Khi kiểm tra ban đầu, ổ chứa dự án còn khoảng 24 GiB; đây không phải đảm bảo đủ chỗ clone. Khuyến nghị dự trù khoảng 40 GiB trống hoặc kiểm tra dung lượng thực của hai disk images + images Docker. Không tự xóa dữ liệu để lấy chỗ.
- Bật UTM Settings/Preferences → **Regenerate MAC addresses on clone** nếu phiên bản có mục này. Kiểm tra cả MAC và VM UUID không trùng sau khi clone.
- Đặt cả hai adapter ở **Shared Network**. Với QEMU, không dùng Emulated VLAN tách riêng mặc định. Chưa cần Bridged qua Wi-Fi. Nếu Shared không cho hai VM reach nhau trong cấu hình UTM cụ thể, sửa mạng UTM trước, không thêm Docker để che lỗi.

## 2. Danh tính sau clone

Trong A:

```bash
sudo hostnamectl set-hostname dn-a
```

Trong B:

```bash
sudo hostnamectl set-hostname dn-b
```

Nếu `/etc/hosts` có dòng `127.0.1.1 old-hostname`, sửa hostname của dòng đó cho khớp. Nếu cloud-init quản lý hostname, kiểm tra sau reboot và đặt `preserve_hostname: true` trong cấu hình cloud-init của bản clone khi cần.

Trên từng VM:

```bash
hostname
uname -m
cat /etc/machine-id
ip -br link
ip -br address
ip route
```

MAC, IP và machine-id phải khác nhau. Nếu machine-id trùng, **chỉ trên bản clone dành riêng cho lab**, từ UTM console và sau khi xác nhận UTM đã tạo UUID riêng:

```bash
sudo rm -f /etc/machine-id /var/lib/dbus/machine-id
sudo systemd-machine-id-setup
sudo ln -s /etc/machine-id /var/lib/dbus/machine-id
sudo reboot
```

So sánh lại sau reboot. systemd có thể lấy ID từ hypervisor UUID; nếu vẫn trùng, sửa UUID của VM trong UTM trước. Không chạy thao tác đổi danh tính này trên VM gốc đang sử dụng cho công việc khác.

Nếu đã clone một Ubuntu có SSH server, host keys cũng bị sao chép. Tạo lại **trên bản clone**, dùng UTM console để tránh mất phiên:

```bash
sudo rm -f /etc/ssh/ssh_host_*
sudo ssh-keygen -A
sudo systemctl restart ssh
```

Không chia sẻ private key. Kiểm tra `authorized_keys` và thông tin đăng nhập mà VM gốc mang theo.

Nếu VM có IP tĩnh từ trước, sửa IP trong Netplan/NetworkManager hoặc chuyển về DHCP. Không copy nguyên IP tĩnh cho hai máy. Nếu Docker đã cài, kiểm tra `docker ps -a` và trạng thái Swarm. **Không clone một Docker node đang thuộc Swarm rồi dùng ngay như node mới.** Bộ lab không tự xóa `/var/lib/docker` hoặc rời một Swarm có sẵn. Với template có Swarm/data quan trọng, dùng template Ubuntu sạch hơn.

## 3. Xác minh đường mạng UTM trước

Gọi IP của A là `A_IP`, IP của B là `B_IP`. Chọn địa chỉ NIC Shared Network, không chọn `127.0.0.1`, `docker0`, hoặc bridge container.

```bash
# A: thay bằng IP thật của B
ping -c 4 <B_IP>
# B: thay bằng IP thật của A
ping -c 4 <A_IP>
```

Trong cả hai VM, `curl -I https://download.docker.com` cần hoạt động để tải Docker/images. Kiểm tra đồng bộ giờ bằng `timedatectl status`.

## 4. Chép bộ lab và cài Docker Engine

Trong từng VM, cài SSH nếu chưa có:

```bash
sudo apt update
sudo apt install -y openssh-server
sudo systemctl enable --now ssh
```

Từ Terminal trên Mac, thay `YOUR_USER`, `A_IP`, `B_IP` bằng giá trị thật; không gõ nguyên dấu `< >`:

```bash
scp -r /Users/NhatDuy/Downloads/docker-networking YOUR_USER@A_IP:~/docker-networking
scp -r /Users/NhatDuy/Downloads/docker-networking YOUR_USER@B_IP:~/docker-networking
```

Chép lần đầu khi thư mục đích chưa tồn tại để tránh lồng thêm một thư mục cùng tên. Nếu chuyển từ bản zip, giải nén một lần thành `~/docker-networking` trên từng VM. Nếu source nằm trong UTM shared folder, nên copy vào filesystem Ubuntu trước khi build.

Trong từng Ubuntu:

```bash
cd ~/docker-networking
bash scripts/install-ubuntu.sh
```

Đăng xuất/đăng nhập lại rồi:

```bash
docker version
docker compose version
cp .env.example .env
nano .env
```

Sửa `A_IP`, `B_IP` giống nhau trên hai VM; thay password Grafana. Không dùng `sudo` cho mọi lệnh Docker nếu membership đã có hiệu lực. Script giữ nguyên Docker cũ nếu đã cài; cần Compose hỗ trợ `!reset` (khuyến nghị >=2.24.4). Cài từ repository Docker chính thức; không cần Docker Desktop trong Ubuntu.

## 5. Chạy direct trước

B:

```bash
bash scripts/lab.sh b-up direct
docker compose -f compose.b.yml --profile bench ps
```

A:

```bash
bash scripts/lab.sh a-up direct
bash scripts/lab.sh check direct
```

Kết quả `/summary` phải có `count: 256`, `mean_temperature` và `source` là IP B. Bằng chứng: chụp hai cửa sổ có hostname, `docker ps` và JSON. `/health` chỉ kiểm tra tiến trình local; `/summary` mới chứng minh gọi xuyên VM.

## 6. Tạo Swarm và hai overlay

Trên A:

```bash
bash scripts/swarm-init.sh
```

Lấy **worker join command** mà script in ra, chạy trên B, thêm `--advertise-addr B_IP --data-path-addr B_IP` với IP thật. Ví dụ dạng lệnh (không phải token thật):

```bash
docker swarm join --token TOKEN_FROM_A A_IP:2377 --advertise-addr B_IP --data-path-addr B_IP
```

Trên A:

```bash
docker node ls
docker network inspect dn-overlay dn-encrypted
```

Cần hai node `Ready`, A manager và B worker. `dn-overlay` là overlay attachable, `dn-encrypted` có thêm option `encrypted`. Không publish Docker API 2375.

Các luồng phải được phép giữa đúng hai VM:

| Traffic | Hướng / mục đích |
|---|---|
| TCP 2377 | B → A, Swarm management |
| TCP+UDP 7946 | Hai chiều, discovery/gossip |
| UDP 4789 | Hai chiều, VXLAN data plane |
| IP protocol 50 / ESP | Hai chiều, encrypted overlay; đây không phải “port 50” |
| TCP 8080, TCP+UDP 5201 | A → B trong direct, TCP control cần cho cả UDP iperf |
| TCP 22 | Mac → VM để SSH |

Không tắt firewall toàn bộ để thử. Trên clone lab với firewall đang bật, cho phép đúng peer và luồng ở trên, rồi kiểm tra lại. Docker có quy tắc forwarding riêng: **không mặc định một UFW deny sẽ chặn được port đã publish**. Security test trong bộ này dùng bỏ port mapping để thu hẹp bề mặt truy cập, không giả định UFW tự làm điều đó.

## 7. Chuyển mode — B trước, A sau

B:

```bash
bash scripts/lab.sh b-up overlay
```

A:

```bash
bash scripts/lab.sh a-up overlay
bash scripts/lab.sh check overlay
```

Lặp lại với `encrypted`. A/B luôn phải cùng mode. Script tạo một container `dn-anchor-<mode>` chạy sleep để giữ attachment mạng external trên từng node; container này không xử lý dữ liệu ứng dụng. App containers được thay mạng và B không còn publish 8080/5201 ở overlay modes.

Nếu network/subnet Docker trùng mạng UTM/VPN có sẵn, chọn dải subnet overlay không trùng và tạo lại **chỉ các mạng lab khi không còn endpoint**, rồi ghi dải đã dùng. Không xóa mạng đang phục vụ dự án khác.

## 8. Mở giao diện từ Mac

Grafana/Prometheus/processor trên A chỉ bind loopback của **VM A**. `localhost` trên Mac không phải `localhost` trong VM. Từ Mac:

```bash
ssh -N -L 3000:127.0.0.1:3000 -L 9090:127.0.0.1:9090 -L 8081:127.0.0.1:8081 YOUR_USER@A_IP
```

Giữ terminal này mở. Truy cập `http://localhost:3000`, `http://localhost:9090` và `http://localhost:8081/summary` trên Mac. Đây là tunnel quản trị xem dashboard, **không** nằm trong ba đường dữ liệu benchmark.

## 9. Dừng và giữ kết quả

Chạy `bash scripts/lab.sh a-down <mode-cuoi>` trên A, tương tự `b-down` trên B. Các lệnh này chỉ dừng/xóa container và network Compose của lab, giữ volume dashboard/Prometheus. Không chạy `docker system prune` hoặc xóa VM khi chưa lấy kết quả.

Từ Mac, sau khi tạo thư mục đích riêng:

```bash
mkdir -p collected/a collected/b
scp -r YOUR_USER@A_IP:~/docker-networking/results collected/a/
scp -r YOUR_USER@B_IP:~/docker-networking/results collected/b/
```

Tắt hai VM bằng shutdown khi không dùng để giải phóng RAM. Swarm và images vẫn tồn tại cho buổi sau.
