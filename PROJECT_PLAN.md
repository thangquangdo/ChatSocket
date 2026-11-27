# Kế Hoạch & Kiến Trúc Dự Án ChatSocket (P2P LAN Chat)

Tài liệu này tóm tắt sơ đồ kiến trúc hệ thống, danh sách các task chính và bảng phân công nhiệm vụ chi tiết cho 3 thành viên (dựa trên [LoTrinh.docx](LoTrinh.docx)).

---

## 1. Sơ đồ kiến trúc hệ thống (P2P Peer Architecture)

Mỗi máy chạy `lanchat.py` là một **Peer** bình đẳng (vừa làm Server lắng nghe, vừa làm Client kết nối). Bên trong một Peer gồm 4 tầng tương tác qua bộ nhớ dùng chung `ChatState`:

```mermaid
flowchart TB
    UI["Tầng Giao diện Console - Main Thread\n(ui.py: prompt_toolkit + patch_stdout)\nLệnh: /list, /chat, /send, /status, /help, /quit"]
    STATE["Bộ nhớ dùng chung - Thread-Safe\n(state.py: ChatState + threading.Lock)\n- peers: (ip, tcp_port) -> name, status, last_seen\n- current_chat, messages, unread, connections"]
    UDP["Tầng Khám phá mạng - UDP Port 9999\n(udp_layer.py)\n- udp_broadcaster: gửi HELLO mỗi 3s\n- udp_listener: nhận HELLO & timeout sau 10s"]
    TCP["Tầng Truyền tải - TCP Socket\n(tcp_layer.py)\n- tcp_acceptor: đón kết nối mới\n- tcp_receiver: đọc stream MSG / FILE\n- send_file: luồng riêng gửi từng mảnh file"]
    PROTO["Quy chuẩn gói tin\n(protocol.py)\nHELLO | MSG | FILE"]

    UI <-->|"Đọc danh sách, lưu/đọc tin nhắn (qua Lock)"| STATE
    UDP <-->|"Cập nhật peer online / xóa peer timeout"| STATE
    TCP <-->|"Lưu tin nhắn đến, quản lý socket đang mở"| STATE
    UDP -.->|"Dùng build_hello / parse_hello"| PROTO
    TCP -.->|"Dùng build_msg_packet / build_file_header"| PROTO
```

### Luồng dữ liệu chính (End-to-End)
1. **Khởi động ([lanchat.py](lanchat.py)):** Khởi tạo `ChatState`, bật 3 luồng nền (`udp_broadcaster`, `udp_listener`, `tcp_acceptor`) và chạy `run_ui(state)` ở Main Thread.
2. **Nhận diện (UDP):** Mỗi 3s, `udp_broadcaster` phát `HELLO|<tên>|<tcp_port>|<trạng_thái>` tới `255.255.255.255:9999`. Máy khác bắt được qua `udp_listener` sẽ gọi `state.update_peer(...)`. Nếu quá 10s không nhận lại `HELLO`, `state.remove_stale_peers(10.0)` sẽ xóa peer đó.
3. **Chat & Gửi file (TCP):** Khi người dùng gõ `/chat <tên>` và nhắn tin hoặc `/send <đường_dẫn>`, UI gọi sang `tcp_layer.py` để mở/tái sử dụng kết nối TCP tới `(ip, tcp_port)` của đối phương và gửi gói tin có độ dài (`MSG|<len>|<text>` hoặc `FILE|<filename>|<size>|<raw_bytes>`).

---

## 2. Danh sách các Task chính của dự án

| Giai đoạn | Mã Task | Nội dung | Trạng thái |
| :--- | :---: | :--- | :---: |
| **GĐ 1: Khung dự án** | T1.1 | Chốt cấu trúc thư mục, `ChatState` (`state.py`), `protocol.py` và điểm chạy `lanchat.py` | Đã xong (khung) |
| **GĐ 2: Khám phá mạng** | T2.1 | Gửi gói `HELLO` broadcast mỗi 3s trên cổng UDP `9999` | Chưa làm |
| | T2.2 | Lắng nghe UDP `9999`, lọc bỏ gói của chính mình, xử lý timeout `10s` | Chưa làm |
| **GĐ 3: Truyền tải TCP** | T3.1 | Mở cổng TCP lắng nghe (`tcp_acceptor`) và tạo luồng `tcp_receiver` cho mỗi kết nối | Chưa làm |
| | T3.2 | Viết hàm đọc chính xác `N` bytes từ TCP stream (`recv_exact`) và bóc tách header `MSG` / `FILE` | Chưa làm |
| | T3.3 | Cài đặt `ensure_connection`, `send_text_message` và `send_file` (chạy luồng riêng không block chat) | Chưa làm |
| **GĐ 4: Giao diện CLI** | T4.1 | Dựng vòng lặp nhập liệu bằng `prompt_toolkit` (`PromptSession` + `patch_stdout`) | Chưa làm |
| | T4.2 | Cài đặt các lệnh `/list`, `/chat`, `/send`, `/status`, `/help`, `/quit` & thông báo unread | Chưa làm |
| **GĐ 5: Ghép & Test** | T5.1 | Test ghép nối giữa 2–3 máy chung Wi-Fi/LAN (chat, unread, gửi file lớn, tắt app đột ngột) | Chưa làm |
| | T5.2 | Hoàn thiện báo cáo 5–10 trang (vẽ sơ đồ kiến trúc, luồng dữ liệu, ảnh chụp màn hình demo) | Chưa làm |

---

## 3. Phân công nhiệm vụ chi tiết cho 3 người

### Thắng (Lead — Kiến trúc lõi & Tầng UDP)
- **Nhánh Git:** `feat/udp-discovery`
- **File phụ trách:** `state.py`, `protocol.py`, `lanchat.py`, `udp_layer.py`
- **Nhiệm vụ cụ thể:**
  1. Giữ ổn định khung lõi `state.py`, `protocol.py`, `lanchat.py`.
  2. Tìm hiểu `socket.SOCK_DGRAM`, `SO_BROADCAST`, `SO_REUSEADDR`.
  3. Hoàn thiện `udp_broadcaster(state)`: mỗi `3.0` giây gọi `state.get_identity()`, đóng gói bằng `protocol.build_hello(...)` và gửi tới `255.255.255.255:9999`.
  4. Hoàn thiện `udp_listener(state)`: lắng nghe cổng `9999`, giải mã bằng `protocol.parse_hello(...)`, bỏ qua gói của chính máy mình, gọi `state.update_peer(...)` và `state.remove_stale_peers(10.0)` để phát hiện peer offline sau 10 giây.
  5. Quản lý GitHub: review Pull Request, xử lý merge conflict và điều phối test ghép nối toàn hệ thống (GĐ 5).

### Thành (Tầng Truyền tải dữ liệu — TCP)
- **Nhánh Git:** `feat/tcp-core`
- **File phụ trách:** `tcp_layer.py`
- **Nhiệm vụ cụ thể:**
  1. Hoàn thiện `tcp_acceptor(state)` và `ensure_connection(peer_key, state)` trong `tcp_layer.py`.
  2. Viết hàm `recv_exact(sock, n)` để đọc đủ byte trên luồng TCP, tránh lỗi cắt/dính gói tin khi mạng chậm hoặc gửi liên tiếp.
  3. Hoàn thiện `tcp_receiver(...)` xử lý cả 2 loại gói `MSG` (in thẳng nếu đang mở đúng khung chat, hoặc tăng unread và báo `[*]`) và `FILE` (lưu vào thư mục `Downloads`).
  4. Hoàn thiện `send_text_message(...)` và `send_file(...)` (tạo Thread riêng đọc file theo từng chunk `4096` bytes để gửi không block chat).
  5. Tự test gửi/nhận tin nhắn và file qua TCP giữa 2 terminal (`127.0.0.1:5000` và `127.0.0.1:6000`).

### Vinh (Giao diện Console UI & Kiểm thử / Báo cáo)
- **Nhánh Git:** `feat/console-ui`
- **File phụ trách:** `ui.py` (và hỗ trợ tài liệu báo cáo)
- **Nhiệm vụ cụ thể:**
  1. Tìm hiểu thư viện `prompt_toolkit` (`PromptSession`, `patch_stdout`).
  2. Hoàn thiện `run_ui(state)` để cố định dòng nhập `>` ở đáy màn hình, không bị trôi chữ khi luồng UDP/TCP in thông báo.
  3. Xử lý đầy đủ các lệnh:
     - `/list`: gọi `state.get_online_peers()` và in bảng danh sách kèm trạng thái, số tin chưa đọc.
     - `/chat <tên>`: gọi `state.find_peer_by_name(tên)` -> `state.set_current_chat(peer_key)` và hiển thị lại lịch sử tin nhắn.
     - `/send <đường_dẫn>`: kiểm tra file tồn tại và gọi `tcp_layer.send_file(...)`.
     - `/status <trạng_thái>`: gọi `state.set_my_status(...)`.
     - `/help` và `/quit` (gọi `state.close_all()`).
  4. Tự test UI bằng cách tạm thêm 1–2 peer giả vào `state.peers` trước khi ghép với code UDP/TCP thật.
  5. Chuẩn bị kịch bản test End-to-End và tổng hợp hình ảnh, sơ đồ cho báo cáo cuối kỳ.
