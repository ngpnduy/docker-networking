# Quy trình phối hợp Người 1 (Duy) – Người 2 cho Task 3

*Docker Networking Lab · bản dùng cho buổi lab · chi tiết lệnh gốc: `docs/02`, `docs/03`, `nguoi2/runbook-nguoi2.md`*

## 1. Ai làm gì

| | Người 1 — Duy | Người 2 — bạn |
|---|---|---|
| Phụ trách | Hạ tầng (2 VM, Docker, Swarm), mode **direct** (port mapping) | Mode **overlay** và **encrypted**, đo hiệu năng, tổng hợp, viết so sánh |
| Thao tác trong buổi lab | **VM B** (dn-b) và Mac | **VM A** (dn-a) |
| Kết quả bàn giao | Thông số Mac/VM, ảnh 2 VM + container, sơ đồ kiến trúc, raw direct × 3, mô tả direct | Raw overlay × 3 + encrypted × 3, resource 9 lượt, bằng chứng overlay, bảng 5 metric, mục 3.2 (overlay) – 3.5 |

Trong mọi lượt đo: **B (Duy) đổi mode trước, A (bạn) sau.** Lệnh benchmark luôn chạy trên A.

## 2. Quy ước chung — chốt trước buổi lab

1. **Cách bạn vào VM.** Hai VM nằm trên Mac của Duy. Chọn một trong hai:
   - (a) Duy chia sẻ màn hình, bạn đọc lệnh, Duy gõ trên cả A và B. Cách này nhanh, không phải cài thêm gì.
   - (b) Duy thêm SSH public key của bạn vào VM A và mở đường SSH cho bạn. Không gửi mật khẩu macOS hay mật khẩu VM qua chat.
2. **Một người cầm quyền đổi mode** ở mỗi lượt. Trước khi chạy, nhắn trạng thái theo mẫu:
   `[A+B] mode=overlay · lượt overlay r2 · bắt đầu 08:15 UTC · đang đo, không chạm VM`
3. **Trong lúc đo không chạy gì khác:** không scan (Người 3), không Grafana/Prometheus (Người 4), không tải image, không mở app nặng trên Mac. Mac cắm sạc, không sleep.
4. **Tên tag bắt buộc** cho `resources.sh`: `<mode>-r<n>-idle` và `<mode>-r<n>-busy`, ví dụ `encrypted-r3-busy`. Sai tên thì script tổng hợp không ghép được dữ liệu.
5. **Không xóa dữ liệu.** Lượt hỏng thì giữ lại, ghi lý do, đo lại với nhãn `r2-retry`.

## 3. Trước buổi lab

| Duy | Bạn |
|---|---|
| Lấy **bản repo mới** (đã sửa lỗi CRLF) để chép vào VM; không dùng thư mục cũ | Gửi Duy file zip repo mới |
| Kiểm tra Mac đủ RAM cho 2 VM, có chỗ trống ổ đĩa | Đọc tài liệu này và `nguoi2/mau-report-task3` |
| Hẹn giờ, chuẩn bị cách cho bạn truy cập (mục 2) | Tạo file `nguoi2/nhat-ky-do.md` (mẫu ở mục 11) |
| | Chạy `python3 -m unittest discover -s tests -v` trên máy mình: phải pass |

## 4. Giai đoạn 1 — Duy dựng hạ tầng (bạn chờ) · khoảng 1–2 giờ

Duy làm theo `docs/02` mục 1–4: clone 2 VM Ubuntu khác MAC/machine-id/IP, SSH được, cài Docker, chép lab, tạo `.env` với `A_IP`, `B_IP` thật trên **cả hai** VM.

Trên mỗi VM, Duy kiểm tra file không còn CRLF: `file scripts/*.sh` không được có chữ `CRLF`.

**Chuyển giai đoạn khi:** hai VM ping được nhau, `docker version` chạy không cần sudo.

## 5. Giai đoạn 2 — Ghi thông số và chạy direct (cùng làm) · 30–60 phút

**Ghi thông số môi trường** — chạy trên **cả A và B** (bằng chứng cho mục 3.1 report):

```bash
mkdir -p results
{ hostname; uname -a; lscpu; free -h; docker version; docker compose version; ip -br address; ip route; } \
  > "results/env-$(hostname)-$(date -u +%Y%m%dT%H%M%SZ).txt" 2>&1
```

**Chạy direct:**

| Bước | Duy — VM B | Bạn — VM A |
|---|---|---|
| 1 | `bash scripts/lab.sh b-up direct` | chờ |
| 2 | | `bash scripts/lab.sh a-up direct` |
| 3 | | `bash scripts/lab.sh check direct` → JSON có `"count": 256` |
| 4 | Chụp ảnh: hostname + `docker ps` trên B | Chụp ảnh: hostname + `docker ps` + JSON trên A |

**Chuyển giai đoạn khi:** `/summary` trả count=256, `source` là IP của B. Đây là mốc M1.

## 6. Giai đoạn 3 — Swarm và hai mạng overlay · 15–30 phút

| Bước | Duy | Bạn |
|---|---|---|
| 1 | Trên **A**: `bash scripts/swarm-init.sh` (tạo Swarm, `dn-overlay`, `dn-encrypted`, in join command) | quan sát |
| 2 | Trên **B**: chạy join command, thêm `--advertise-addr B_IP --data-path-addr B_IP`. **Che token khi chụp/chia sẻ màn hình** | |
| 3 | | Trên A: `docker node ls` → 2 node `Ready` |
| 4 | | Trên A: `docker network inspect dn-overlay dn-encrypted --format '{{.Name}} {{.Driver}} {{.Attachable}} {{json .Options}}'` → chỉ `dn-encrypted` có `"encrypted"`. Chụp ảnh |

Nếu B không join được: kiểm tra TCP 2377, TCP/UDP 7946, UDP 4789 và ESP giữa hai VM (`docs/02` mục 6).

## 7. Giai đoạn 4 — Kiểm chứng overlay và encrypted (bạn chủ trì) · 30–60 phút

Làm lần lượt `overlay`, sau đó `encrypted`:

| Bước | Duy — VM B | Bạn — VM A |
|---|---|---|
| 1 | `bash scripts/lab.sh b-up overlay` | chờ |
| 2 | `bash scripts/overlay-check.sh b overlay` → `Result: 0 failure(s)` | |
| 3 | | `bash scripts/lab.sh a-up overlay` |
| 4 | | `sudo -v` (nhập mật khẩu VM một lần) |
| 5 | | `bash scripts/overlay-check.sh a overlay --capture` → `Result: 0 failure(s)` |
| 6 | | Lặp bước 1–5 với `encrypted` |

Kết quả mong đợi của `--capture`: **overlay** có gói VXLAN và `ESP=0`; **encrypted** có gói ESP và VXLAN=0. Nếu encrypted vẫn thấy VXLAN cleartext: dừng lại, ghi nhận, báo cả nhóm (xem runbook mục 7).

**Ảnh cần chụp:** cuối `check.txt` của A ở encrypted (DNS, count=256, số gói ESP); `check.txt` của B cho thấy không publish port.

**Chuyển giai đoạn khi:** cả 4 lần check (A/B × overlay/encrypted) đều 0 FAIL. Đây là mốc M2.

## 8. Giai đoạn 5 — Đo 9 lượt (cùng làm, độc quyền thời gian lab) · 1,5–2,5 giờ

**Trước lượt đầu tiên:** trên A chạy `bash scripts/lab.sh monitor-stop direct`; nhắn cả nhóm không dùng VM; kiểm tra Mac không có Memory Pressure đỏ.

**Thứ tự — không đổi:**

| # | Lượt | # | Lượt | # | Lượt |
|---|---|---|---|---|---|
| 1 | direct r1 | 4 | overlay r2 | 7 | encrypted r3 |
| 2 | overlay r1 | 5 | encrypted r2 | 8 | direct r3 |
| 3 | encrypted r1 | 6 | direct r2 | 9 | overlay r3 |

**Mỗi lượt** (ví dụ `overlay r2`; thay `MODE` và `rN`). Trên A bạn cần **hai terminal**.

| Bước | Duy — VM B | Bạn — VM A |
|---|---|---|
| 1. Đổi mode | `bash scripts/lab.sh b-up overlay` → báo "B xong" | chờ |
| 2. Đổi mode | | `bash scripts/lab.sh a-up overlay` |
| 3. Xác nhận | | `bash scripts/lab.sh check overlay` → count=256 |
| 4. Idle (cùng lúc) | `bash scripts/resources.sh b overlay-r2-idle` | `bash scripts/resources.sh a overlay-r2-idle` |
| 5. Sau ~30 giây | Ctrl+C | Ctrl+C |
| 6. Bật busy (cùng lúc) | `bash scripts/resources.sh b overlay-r2-busy` (để chạy) | Terminal 1: `bash scripts/resources.sh a overlay-r2-busy` (để chạy) |
| 7. Đo (~4 phút) | không chạm gì | Terminal 2: `bash scripts/benchmark.sh overlay r2` |
| 8. Kết thúc | Ctrl+C khi bạn báo xong | Ctrl+C terminal 1; ghi nhật ký (giờ, thư mục, ghi chú) |

Nghỉ khoảng như nhau giữa các lượt (ví dụ 1–2 phút). Lượt direct (1, 6, 8) chạy giống hệt, chỉ đổi mode thành `direct`; thư mục direct tính vào phần bàn giao của Duy.

**Lượt bị lỗi** (iperf busy, timeout, script dừng): không xóa, ghi lý do vào nhật ký, sửa nguyên nhân, đo lại với nhãn `r2-retry` (tag resource cũng `overlay-r2-retry-idle/busy`). Sau buổi lab chuyển thư mục hỏng sang `archive/`.

## 9. Giai đoạn 6 — Kết thúc buổi lab · 15 phút

| Duy | Bạn |
|---|---|
| Trên B: `bash scripts/lab.sh b-down <mode cuối>` | Trên A: `bash scripts/lab.sh a-down <mode cuối>` |
| Từ Mac gom dữ liệu của cả hai VM: `mkdir -p collected/a collected/b`, rồi `scp -r USER@A_IP:~/docker-networking/results collected/a/` và `scp -r USER@B_IP:~/docker-networking/results collected/b/` | Kiểm tra đủ 9 thư mục benchmark, 36 thư mục resource (9 lượt × 2 VM × idle/busy), 4 thư mục check |
| Gửi bạn `collected/` (nén zip) và các ảnh chụp | Gửi Duy file nhật ký |
| Không chạy `docker system prune`, không xóa VM | |

## 10. Giai đoạn 7 — Sau buổi lab

**Bạn:**

```bash
mkdir results-all
cp -r collected/a/results/* results-all/
cp -r collected/b/results/resources-b-* collected/b/results/check-b-* collected/b/results/env-* results-all/
python3 scripts/compare-modes.py results-all --csv results-all/task3-per-run.csv -o results-all/task3-comparison.md
# Windows: python scripts/compare-modes.py ... (giống hệt, chỉ đổi python3 thành python)
```

1. Đọc mục **Checks** cuối `task3-comparison.md`; xử lý hết cảnh báo (thiếu lượt, thiếu resource, UDP không đạt rate…).
2. Điền số vào `nguoi2/mau-report-task3` (bản đồ kết quả) và `nguoi2/task3-draft.md` (văn bản tiếng Anh).
3. Gửi Người 4: đoạn report, các bảng, ảnh có caption, `results-all/`, nhật ký, 2–3 ý reflection.

**Duy:** viết mục 3.1 (testbed) và phần port mapping của 3.2; gửi bạn để thống nhất cách gọi tên ba cấu hình và số liệu; gửi Người 4 ảnh và sơ đồ.

## 11. Mẫu nhật ký phiên đo

| # | Lượt | Bắt đầu (UTC) | Kết thúc (UTC) | check OK | Thư mục kết quả | Ghi chú (lỗi, đo lại, Mac nóng/swap…) |
|---|---|---|---|---|---|---|
| 1 | direct r1 | | | | | |
| 2 | overlay r1 | | | | | |
| 3 | encrypted r1 | | | | | |
| 4 | overlay r2 | | | | | |
| 5 | encrypted r2 | | | | | |
| 6 | direct r2 | | | | | |
| 7 | encrypted r3 | | | | | |
| 8 | direct r3 | | | | | |
| 9 | overlay r3 | | | | | |

Đầu buổi ghi thêm: ngày, model Mac, Mac cắm sạc (có/không), Memory Pressure, ai điều khiển A, ai điều khiển B.

## 12. Sự cố nhanh

| Triệu chứng | Ai xử lý | Làm gì |
|---|---|---|
| `set: pipefail: invalid option name` | Duy | Thư mục lab còn CRLF → chép lại bản repo mới |
| `/summary` lỗi ở direct | Duy | Kiểm tra `B_IP` trong `.env`, container data trên B, cổng 8080 |
| `b-up overlay` báo không tìm thấy network | Duy | B đã join Swarm? `docker logs dn-anchor-overlay` |
| overlay-check FAIL ở DNS hoặc `/summary` | Bạn + Duy | Hai VM cùng mode? UDP 4789, TCP/UDP 7946, MTU |
| Chỉ encrypted lỗi | Duy | ESP (IP protocol 50) bị chặn giữa hai VM |
| `--capture` báo SKIP | Bạn | Chạy `sudo -v` rồi chạy lại |
| iperf báo server busy | Cả hai | Có phép đo khác đang chạy; chờ, chạy lại với nhãn retry |
| Số liệu dao động mạnh giữa các lượt | Cả hai | Kiểm tra Memory Pressure, app nền; ghi vào nhật ký |

## 13. Tổng thời gian dự kiến

| Giai đoạn | Thời gian | Có cả hai người? |
|---|---|---|
| 1 — Dựng hạ tầng | 1–2 giờ | Chỉ Duy |
| 2 — Thông số + direct | 30–60 phút | Có |
| 3 — Swarm | 15–30 phút | Có |
| 4 — Kiểm chứng overlay | 30–60 phút | Có |
| 5 — Đo 9 lượt | 1,5–2,5 giờ | Có |
| 6 — Kết thúc | 15 phút | Có |

Giai đoạn 2–6 nên làm trong **một buổi liền** (khoảng 3–5 giờ) để điều kiện máy giống nhau giữa các lượt.
