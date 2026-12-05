# Người 2 — overlay, encrypted overlay và tổng hợp hiệu năng

Việc của Người 2 (theo `docs/01-phan-cong.md`): kiểm tra hai node, chuyển hai chế độ overlay, phối hợp Người 1 đo luân phiên ba cấu hình, thu resource trên A, tổng hợp raw JSON/CSV, viết phần so sánh Task 3.

Tài liệu này chỉ thêm những gì riêng của Người 2. Quy tắc đo chung vẫn là `docs/03-do-hieu-nang.md`.

| Bàn giao cho Người 4 | File / vị trí |
|---|---|
| Raw overlay × 3, encrypted × 3 (Người 1 giữ direct × 3) | `results/overlay-r*-*/`, `results/encrypted-r*-*/` |
| Resource idle/busy trên A **và** B cho cả 9 lượt | `results/resources-{a,b}-<mode>-r<n>-{idle,busy}-*/` |
| Bằng chứng overlay chạy đúng (2 node, DNS, không publish port, ESP) | `results/check-{a,b}-{overlay,encrypted}-*/check.txt` + 2–3 ảnh |
| Bảng so sánh 5 nhóm metric + bảng resource + bảng chênh lệch | `results/task3-comparison.md` (sinh tự động) |
| Đoạn report tiếng Anh 3.2 (overlay), 3.3, 3.4, 3.5 | `nguoi2/task3-draft.md` sau khi điền số |
| Nhật ký phiên đo | `nguoi2/nhat-ky-do.md` (mẫu ở mục 5) |
| 2–3 ý cho reflection Task 6 | gửi Người 4 |

## 0. Trước buổi lab (làm ở nhà, không cần VM)

1. **Lỗi xuống dòng CRLF đã được sửa trong bản này.** Bản zip cũ được checkout trên Windows nên mọi file có CRLF; trên Ubuntu `bash scripts/lab.sh` sẽ báo `set: pipefail: invalid option name` và `B_IP` trong `.env` dính ký tự `\r`. Commit này thêm `.gitattributes` (`eol=lf`) và đã đổi toàn bộ file sang LF. Khi chép lab vào VM, dùng bản này hoặc `git clone`, không dùng lại thư mục cũ. Kiểm tra nhanh trên VM: `file scripts/*.sh` không được có chữ `CRLF`.
2. Chạy test trên máy có Python 3: `python3 -m unittest discover -s tests -v` — phải có 2 test `CompareModesTests` pass.
3. Đọc `nguoi2/task3-draft.md` để biết cần số nào, ảnh nào.

## 1. Kiểm tra hai node (mốc M1 → M2)

Sau khi Người 1 đã chạy `swarm-init.sh` trên A và join B. Trên A:

```bash
docker node ls          # 2 node Ready; A = Leader, B = worker
docker network inspect dn-overlay dn-encrypted --format '{{.Name}} {{.Driver}} {{.Attachable}} {{json .Options}}'
```

`dn-encrypted` phải có `"encrypted":""` trong Options, `dn-overlay` thì không. Chụp ảnh lệnh này (che join token nếu còn trên màn hình).

## 2. Bật và kiểm chứng từng chế độ overlay

Luôn **B trước, A sau**, cùng mode trên hai VM:

```bash
# B
bash scripts/lab.sh b-up overlay
bash scripts/overlay-check.sh b overlay
# A
bash scripts/lab.sh a-up overlay
sudo -v                                        # để bước capture không hỏi mật khẩu giữa chừng
bash scripts/overlay-check.sh a overlay --capture
```

Lặp lại với `encrypted`. Script mới `scripts/overlay-check.sh` ghi bằng chứng vào `results/check-<vm>-<mode>-<UTC>/check.txt` và kết thúc bằng `Result: 0 failure(s)`. Nó kiểm tra:

- A là manager, có 2 node `Ready`; network là overlay/swarm/attachable; option `encrypted` đúng mode.
- Trên B: `data` và `iperf` gắn vào mạng lab và **không còn publish port** (chứng minh traffic thật sự đi overlay, không lén đi port mapping).
- Trên A: processor chạy đúng `METHOD`, `DATA_URL=http://data:8000`, DNS phân giải `data`/`iperf`, ghi MTU interface, `/summary` trả `count=256`, iperf smoke test 2 giây (không phải số đo).
- `--capture`: đếm gói trên NIC của A trong lúc gửi 20 request. **Overlay** phải thấy VXLAN (UDP 4789) và không có ESP; **encrypted** phải thấy ESP và không có VXLAN cleartext. Đây là bằng chứng quan trọng: container của nhóm chạy bằng Compose (standalone, gắn vào mạng attachable), không phải Swarm service, nên **phải xác minh trên dây** rằng mã hóa thật sự áp dụng, không suy ra từ cấu hình.

Không đo mode nào khi `check` còn FAIL. Nếu encrypted lỗi mà overlay chạy: kiểm tra ESP (IP protocol 50) giữa hai VM và MTU, xem `docs/07-nguon-va-xu-ly-loi.md`.

Ảnh nên chụp: phần cuối `check.txt` của A ở encrypted (DNS + count=256 + `ESP=...`), và `check.txt` của B cho thấy không publish port.

## 3. Phiên đo (mốc M3) — 9 lượt, luân phiên

Người 1 điều khiển B, Người 2 điều khiển A. Trước phiên: `bash scripts/lab.sh monitor-stop <mode>` trên A, đóng app nặng trên Mac, không ai chạy scan/capture.

Thứ tự (giữ đúng như `docs/03`):

| # | Vòng 1 | # | Vòng 2 | # | Vòng 3 |
|---|---|---|---|---|---|
| 1 | direct r1 | 4 | overlay r2 | 7 | encrypted r3 |
| 2 | overlay r1 | 5 | encrypted r2 | 8 | direct r3 |
| 3 | encrypted r1 | 6 | direct r2 | 9 | overlay r3 |

Mỗi lượt, ví dụ `overlay r2` (thay mode/rN tương ứng):

| Bước | B (Người 1) | A (Người 2) |
|---|---|---|
| 1. Đổi mode | `bash scripts/lab.sh b-up overlay` | đợi B xong, rồi `bash scripts/lab.sh a-up overlay` |
| 2. Xác nhận | — | `bash scripts/lab.sh check overlay` (count=256) |
| 3. Idle 30 s | `bash scripts/resources.sh b overlay-r2-idle` → Ctrl+C sau ~30 s | `bash scripts/resources.sh a overlay-r2-idle` → Ctrl+C |
| 4. Bật sampler busy | `bash scripts/resources.sh b overlay-r2-busy` (để chạy) | terminal 1: `bash scripts/resources.sh a overlay-r2-busy` |
| 5. Benchmark | — | terminal 2: `bash scripts/benchmark.sh overlay r2` (~4 phút) |
| 6. Kết thúc | Ctrl+C sampler | Ctrl+C sampler; ghi nhật ký |

**Tên tag resources phải đúng dạng `<mode>-r<n>-idle` / `<mode>-r<n>-busy`.** Script tổng hợp ghép resource với lượt đo dựa vào tên này; sai tên sẽ thành `N/A`. Chỉ chạy `overlay-check.sh` khi bật một mode lần đầu, không chạy trong lượt đo (iperf smoke và capture làm nhiễu số).

Lượt bị lỗi: giữ nguyên thư mục, ghi lý do vào nhật ký, chạy lại với nhãn `r2-retry`, rồi **chuyển** (không xóa) thư mục hỏng ra ngoài `results/`, ví dụ `archive/`. Script từ chối chạy khi một mode có hai lượt trùng nhãn.

## 4. Tổng hợp (sau phiên đo)

Gom resource của B về cùng chỗ với kết quả A, ví dụ từ Mac (thay user/IP):

```bash
scp -r user@A_IP:~/docker-networking/results ./results-all
scp -r user@B_IP:~/docker-networking/results/resources-b-* ./results-all/
python3 scripts/compare-modes.py results-all --csv results-all/task3-per-run.csv -o results-all/task3-comparison.md
python3 scripts/report-results.py results-all > results-all/performance-summary.md
```

Trên Windows thay `python3` bằng `python` (hoặc `py`) và dùng `-o` thay cho dấu `>`: PowerShell ghi file bằng `>` theo mã hóa khác UTF-8, làm hỏng các ký tự ±, ≈.

`scripts/compare-modes.py` (mới, chỉ dùng thư viện chuẩn Python) in ra:

- **Table A** — bảng chính đúng 5 nhóm metric đề yêu cầu, mean ± SD qua các lượt; cột resource là VM CPU busy − idle trên A và B.
- **Table B** — số phụ: latency `/summary`, UDP jitter, UDP thực nhận, p95 của phiên stability, tổng attempts/failures.
- **Table C** — resource theo node, khớp mẫu bảng trong `docs/03` mục 5.
- **Table D** — % thay đổi so với port mapping; dấu `≈` khi chênh lệch không lớn hơn tổng hai SD (chỉ là quy tắc sàng lọc với n=3, không phải kiểm định thống kê).
- **Appendix** từng lượt và mục **Checks**: thiếu lượt, thiếu cửa sổ resource, phép đo lỗi, iperf khác version, UDP không đạt offered rate, stability bị timeout.

Xử lý hết các dòng trong **Checks** trước khi chép bảng vào report. File CSV dùng để vẽ biểu đồ cột (Google Sheets/Excel) nếu nhóm muốn thêm hình.

## 5. Mẫu nhật ký phiên đo — tạo `nguoi2/nhat-ky-do.md`

```markdown
Ngày: ____  Mac: ____ (sạc: có/không, Memory Pressure: xanh/vàng)  Người điều khiển A: ____  B: ____

| # | Mode / nhãn | Bắt đầu UTC | Kết thúc UTC | check OK | Thư mục kết quả | Ghi chú (lỗi, chạy lại, host load) |
|---|---|---|---|---|---|---|
| 1 | direct r1 | | | | | |
| 2 | overlay r1 | | | | | |
| … | | | | | | |
```

## 6. Đọc kết quả cho đúng (dùng khi viết 3.4–3.5)

- Chỉ nói “A nhanh/chậm hơn B” khi Table D **không** có `≈`. Có `≈` → “không phân biệt rõ trong setup này”.
- Overlay thêm header VXLAN (~50 byte/gói, MTU overlay thường 1450) và xử lý encap/decap trong kernel; encrypted thêm ESP và mã hóa AES-GCM. Đây là **kỳ vọng theo tài liệu**; phần kết quả phải tách riêng điều **quan sát được**.
- Throughput TCP thấp hơn nhưng VM CPU tăng nhiều hơn → chi phí nằm ở kernel (VXLAN/IPsec), thường không hiện trong CPU container.
- UDP loss chỉ so sánh ở cùng offered rate; nếu Checks báo UDP không đạt rate thì không kết luận loss ở mức đó.
- Hai VM chung một Mac: mạng ảo đi qua RAM/CPU của host, nên throughput tuyệt đối không đại diện mạng vật lý; chỉ so sánh tương đối giữa các mode trong cùng điều kiện.
- SD lớn giữa các lượt → nêu nguyên nhân có thể (host load, nhiệt, swap) dựa trên nhật ký, không bỏ lượt “xấu” nếu không có lý do ghi lại.

## 7. Lỗi hay gặp riêng ở overlay

| Triệu chứng | Kiểm tra |
|---|---|
| `b-up overlay` báo network không tìm thấy | B đã join Swarm chưa (`docker info` → Swarm active)? A đã tạo `dn-overlay`? Xem `docker logs dn-anchor-overlay` |
| `check` FAIL ở DNS | processor/data cùng network? Đổi mode chưa đủ hai VM? `docker network inspect dn-overlay` trên A xem peers |
| DNS được nhưng `/summary` timeout | UDP 4789, TCP/UDP 7946 giữa VM; firewall; MTU |
| Overlay chạy, encrypted không | ESP (protocol 50) bị chặn; MTU với ESP |
| `--capture` báo SKIP | chạy `sudo -v` trước rồi chạy lại |
| `--capture` encrypted vẫn thấy VXLAN cleartext | Mã hóa không áp dụng cho đường này: **ghi đúng như vậy vào report**, báo nhóm, không dùng số “encrypted” như số của đường đã mã hóa |
| `compare-modes.py` báo Duplicate | chuyển thư mục cũ ra ngoài input, không xóa |
