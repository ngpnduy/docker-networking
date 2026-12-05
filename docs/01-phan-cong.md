# Phân công cho 4 người

Có thể thay Người 1–4 bằng tên thật. Đề xuất **Duy là Người 1** vì hai VM nằm trên Mac của Duy. Mọi người đều có phần thực hành và phần viết; Người 4 tích hợp chứ không phải viết lại toàn bộ report cho cả nhóm.

| Người | Phụ trách chính | Thao tác thực tế | Bàn giao và điều kiện xong |
|---|---|---|---|
| **1 — Duy: hạ tầng + port mapping** | VM, Docker, baseline Task 3 | Clone/đặt danh tính hai VM; cài Docker; điền IP; chép bộ lab; init/join Swarm; chạy direct; vận hành resource sampler trên B trong các phiên đo | Bảng thông số VM, IP, version; ảnh hai VM và container; sơ đồ; raw direct × 3; mô tả direct và hạn chế VM cùng host |
| **2 — overlay + đánh giá hiệu năng** | Task 3 overlay/encrypted và tổng hợp | Kiểm tra hai node; chuyển hai chế độ overlay; phối hợp Người 1 đo luân phiên ba cấu hình; thu resource trên A; tổng hợp raw JSON/CSV | Raw overlay × 3 và encrypted × 3; bảng đủ 5 nhóm metric; so sánh theo scenario; giải thích sai số và direct/overlay/encryption |
| **3 — bảo mật** | Task 4 | Đọc cấu hình publish port; scan từ container A khi direct; chuyển overlay và scan lại; chứng minh app vẫn chạy; tùy chọn capture trên NIC VM | Output scan trước/sau, ảnh app-check, bảng rủi ro/biện pháp/giới hạn; phân tích cả default bridge, overlay, MACVLAN; không khẳng định overlay tự xác thực HTTP |
| **4 — monitoring + ghép report** | Task 5 và kiểm tra PDF cuối | Bật Prometheus/Grafana; tạo traffic; nhờ Người 1 bật/tắt delay trên B; chụp đồ thị trước/trong/sau; ghép các phần 1–3 bàn giao vào report có sẵn | Dashboard ít nhất latency + request rate, timeline sự cố và recovery, ảnh có trục/đơn vị, phần Task 5; PDF có đủ Task 1–6 và kiểm tra bảng/sơ đồ/caption |

## Trình tự và phụ thuộc

| Mốc | Người thực hiện | Việc phải xong trước khi chuyển mốc | Thời lượng dự kiến, không phải deadline |
|---|---|---|---|
| M0 — Chuẩn bị | Người 1; người khác đọc runbook và chuẩn bị phần viết | Hai VM khác IP/MAC/machine-id; SSH được; Docker hoạt động | 1–2 giờ, chưa tính tải image hoặc dọn dung lượng |
| M1 — App chạy xuyên VM | Người 1 + 2 | `/summary` trả đúng count=256 ở direct; lưu bằng chứng | 30–60 phút |
| M2 — Cả ba cấu hình chạy | Người 2; Người 1 hỗ trợ B | Cả hai overlay attach được; app và iperf reach được | 45–90 phút |
| M3 — Đo có kiểm soát | Người 1 + 2, độc quyền thời gian lab | 3 lần đo/cấu hình, idle/busy resources cả hai VM, đủ raw data | Khoảng 1,5–2,5 giờ gồm chuyển mode và xác minh |
| M4 — Security | Người 3; Người 1 hỗ trợ B | Scan before/after + positive app check | 30–60 phút |
| M5 — Monitoring | Người 4; Người 1 hỗ trợ B | Traffic baseline, delay, recovery; chụp ảnh và lưu timeline | 30–60 phút |
| M6 — Ghép và kiểm tra | Người 4 + cả nhóm | Không để TBD; mỗi kết luận có bằng chứng; mỗi người góp reflection | 1–2 giờ |

M3–M5 **không chạy cùng lúc**: scan, iperf và lỗi chèn đều làm sai kết quả của nhau. Khi Người 1 chuẩn bị VM, ba người còn lại có thể soạn trước phương pháp đo, bảng rủi ro, caption và bố cục report.

## Cách làm chung khi chỉ có một Mac

- Cách ít setup nhất: Duy chia sẻ màn hình; thành viên phụ trách hướng dẫn lệnh và tự xử lý số liệu/viết phần mình. Có thể dùng phiên điều khiển từ xa đã được nhóm thống nhất.
- Nếu cần tự SSH: mỗi người dùng SSH public key riêng. IP Shared Network của UTM không mặc định truy cập được từ laptop khác. Không chỉ gửi IP VM rồi kỳ vọng mọi người kết nối được.
- Để truy cập từ xa độc lập, có thể dùng VPN/SSH jump host như một **kênh quản trị riêng**, nhưng cần thiết lập bổ sung. Tắt traffic quản trị nặng khi benchmark; không đưa nó vào đường dữ liệu của phép đo.
- Một người cầm quyền đổi mode ở mỗi phiên. Nhắn rõ: mode hiện tại, thời gian bắt đầu/kết thúc, ai đang dùng A/B. Duy không cần cấp mật khẩu tài khoản macOS của mình cho cả nhóm.

## Quy tắc bàn giao

Mỗi người gửi: đoạn report bằng tiếng Anh nếu report gốc dùng tiếng Anh; raw outputs; 2–4 hình có caption; thông số lệnh; kết luận có giới hạn. Lưu theo `results/<method>-<repeat>-<UTC>/`, không ghi đè kết quả.

Người 4 kiểm tra Task 6 vẫn đủ **300–400 từ**, phản ánh kinh nghiệm thật của nhóm. Không dùng mẫu reflection giả trước khi thực hành. Mỗi người gửi 2–3 ý về điều đã học và vấn đề đã xử lý để tổng hợp.
