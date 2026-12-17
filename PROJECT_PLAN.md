# Kế Hoạch & Kiến Trúc Dự Án ChatSocket (P2P LAN Chat)

Tài liệu này tóm tắt sơ đồ kiến trúc hệ thống, danh sách các task chính và bảng phân công nhiệm vụ chi tiết cho 3 thành viên.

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
| **GĐ 1: Khung dự án** | T1.1 | Chốt cấu trúc thư mục, `ChatState` (`state.py`), `protocol.py` và điểm chạy `lanchat.py` | Đã xong |
| **GĐ 2: Khám phá mạng** | T2.1 | Gửi gói `HELLO` broadcast mỗi 3s trên cổng UDP `9999` | Đã xong |
| | T2.2 | Lắng nghe UDP `9999`, lọc bỏ gói của chính mình, xử lý timeout `10s` | Đã xong |
| **GĐ 3: Truyền tải TCP** | T3.1 | Mở cổng TCP lắng nghe (`tcp_acceptor`) và tạo luồng `tcp_receiver` cho mỗi kết nối | Đã xong |
| | T3.2 | Viết hàm đọc chính xác `N` bytes từ TCP stream (`recv_exact`) và bóc tách header `MSG` / `FILE` | Đã xong |
| | T3.3 | Cài đặt `ensure_connection`, `send_text_message` và `send_file` (kết nối & luồng riêng, hiển thị `%`, xóa file lỗi) | Đã xong |
| **GĐ 4: Giao diện CLI** | T4.1 | Dựng vòng lặp nhập liệu bằng `prompt_toolkit` (`PromptSession` + `patch_stdout`) | Đã xong |
| | T4.2 | Cài đặt các lệnh `/list`, `/chat <tên\|số>`, `/send`, `/status <online\|away>`, `/leave`, `/help`, `/quit` & unread | Đã xong |
| **GĐ 5: Ghép & Test** | T5.1 | Test ghép nối giữa 2–3 máy chung Wi-Fi/LAN (chat, unread, gửi file lớn, tắt app đột ngột) | Đang kiểm thử |
| | T5.2 | Hoàn thiện báo cáo 5–10 trang (vẽ sơ đồ kiến trúc, luồng dữ liệu, ảnh chụp màn hình demo) | Chưa làm |

---

## 3. Phân công nhiệm vụ chi tiết cho 3 người

| Thành viên | Nhánh Git | File phụ trách | Nhiệm vụ chính |
| :--- | :--- | :--- | :--- |
| **Thắng (Lead)** | `feat/core` | `state.py`, `lanchat.py` | Giữ ổn định khung lõi & đồng bộ `Lock`, điều phối nhóm, review & merge PR |
| **Thành** | `feat/tcp-core` | `protocol.py`, `tcp_layer.py` | Chuẩn hóa gói tin (`HELLO`/`MSG`/`FILE`), toàn bộ tầng TCP (gửi file đa luồng), kiểm thử & báo cáo |
| **Vinh** | `feat/ui-udp` | `udp_layer.py`, `ui.py` | Tầng UDP (`HELLO` 3s, timeout 10s), giao diện `prompt_toolkit`, xử lý lệnh `/list`, `/chat`, `/send`, `/status`, `/leave`, `/quit` |

### Thắng (Lead — Kiến trúc lõi & Điều phối nhóm)
- **Nhánh Git:** `feat/core`
- **File phụ trách:** `state.py`, `lanchat.py`
- **Mục tiêu:** Đảm bảo bộ nhớ dùng chung an toàn đa luồng, giữ ổn định luồng khởi động ứng dụng và điều phối ghép code toàn nhóm.
- **Nhiệm vụ cụ thể:**
  1. **Giữ ổn định phần lõi:** Quản lý `ChatState` trong `state.py` (dùng `threading.Lock` bảo vệ `peers`, `messages`, `unread`, `connections`) và điểm chạy chính `lanchat.py`.
  2. **Hỗ trợ tích hợp giữa các tầng:** Đảm bảo interface giữa `state.py`, `udp_layer.py`, `tcp_layer.py` và `ui.py` khớp nhau khi ghép nhánh.
  3. **Quản lý GitHub & Ghép code:** Review Pull Request của Thành và Vinh, xử lý merge conflict, tổ chức test End-to-End giữa nhiều máy chung Wi-Fi/LAN.

### Thành (Giao thức gói tin, Tầng Truyền tải TCP & Kiểm thử / Báo cáo)
- **Nhánh Git:** `feat/tcp-core`
- **File phụ trách:** `protocol.py`, `tcp_layer.py`
- **Mục tiêu:** Chịu trách nhiệm toàn bộ quy chuẩn đóng gói dữ liệu, truyền tải tin nhắn/tập tin tin cậy qua TCP và tổng hợp kiểm thử/báo cáo cuối kỳ.
- **Nhiệm vụ cụ thể:**
  1. **Quản lý & hoàn thiện `protocol.py`:**
     - Chốt các hằng số mạng (`UDP_PORT = 9999`, `DEFAULT_TCP_PORT = 5000`, `BROADCAST_INTERVAL = 3.0`, `PEER_TIMEOUT = 10.0`, `BUFFER_SIZE = 4096`).
     - Duy trì/bổ sung các hàm đóng gói & giải mã gói tin: `build_hello`, `parse_hello` (cho tầng UDP) và `build_msg_packet`, `build_file_header` (và gói định danh `IDENT` nếu cần khi kết nối TCP).
  2. **Hoàn thiện `tcp_acceptor(state)` & `ensure_connection(peer_key, state)` (`tcp_layer.py`):** Mở cổng TCP riêng lắng nghe kết nối đến và tái sử dụng/tạo mới kết nối TCP tới peer khác.
  3. **Xử lý stream byte TCP (`recv_exact`):** Viết hàm đọc chính xác `N` bytes từ socket để tránh lỗi cắt gói hoặc dính gói khi mạng chậm hay gửi liên tiếp.
  4. **Hoàn thiện `tcp_receiver(...)` (`tcp_layer.py`):** Bóc tách header `MSG` (lưu vào `state.add_message(...)`, in thẳng nếu đang mở đúng khung chat hoặc tăng unread và báo `[*]`) và `FILE` (đọc đủ kích thước file và lưu vào thư mục `Downloads` mặc định, tránh ghi đè nếu trùng tên).
  5. **Hoàn thiện `send_text_message(...)` & `send_file(...)` (`tcp_layer.py`):** Đảm bảo gửi file chạy trên Thread riêng đọc từng chunk `4096` bytes để không làm đơ giao diện chat chính.
  6. **Tự kiểm thử độc lập:** Test gửi/nhận tin nhắn có dấu tiếng Việt, ký tự `|` và gửi file giữa 2 terminal (`127.0.0.1:5000` và `127.0.0.1:6000`).
  7. **Kiểm thử & Báo cáo:** Viết kịch bản test End-to-End (chat, unread, gửi file lớn, ngắt kết nối 10s), chụp ảnh demo và tổng hợp báo cáo 5–10 trang.

### Vinh (Tầng Khám phá mạng UDP & Giao diện Console UI)
- **Nhánh Git:** `feat/ui-udp`
- **File phụ trách:** `udp_layer.py`, `ui.py`
- **Mục tiêu:** Tự động phát hiện peer trong mạng LAN qua UDP và xây dựng giao diện dòng lệnh mượt mà không bị trôi chữ khi nhận thông báo nền.
- **Nhiệm vụ cụ thể:**
  1. **Tìm hiểu kỹ thuật UDP (`udp_layer.py`):** `socket.SOCK_DGRAM`, `SO_BROADCAST`, `SO_REUSEADDR` và cách lọc IP cục bộ để tránh tự nhận gói tin của chính mình.
  2. **Hoàn thiện `udp_broadcaster(state)` (`udp_layer.py`):** Cứ mỗi `3.0` giây gọi `state.get_identity()`, đóng gói bằng `protocol.build_hello(...)` và phát tới `255.255.255.255:9999`.
  3. **Hoàn thiện `udp_listener(state)` (`udp_layer.py`):** Lắng nghe cổng `9999`, giải mã bằng `protocol.parse_hello(...)`, bỏ qua gói của chính máy mình, gọi `state.update_peer(...)` khi có máy online và `state.remove_stale_peers(10.0)` để đánh dấu offline sau 10 giây không phản hồi.
  4. **Tìm hiểu thư viện `prompt_toolkit` (`ui.py`):** Nắm cách dùng `PromptSession` và `patch_stdout` để giữ dòng nhập `>` cố định ở đáy màn hình.
  5. **Hoàn thiện vòng lặp nhập liệu `run_ui(state)` (`ui.py`):** Phân biệt văn bản thường (gửi tin nhắn tới `current_chat` qua `tcp_layer.send_text_message`) và lệnh điều khiển bắt đầu bằng `/`.
  6. **Cài đặt đầy đủ các lệnh (`ui.py`):**
     - `/list`: gọi `state.get_online_peers()` và in danh sách peer đang online kèm trạng thái, IP/Port và số tin chưa đọc.
     - `/chat <tên>`: gọi `state.find_peer_by_name(tên)` -> `state.set_current_chat(peer_key)` và in lại lịch sử tin nhắn gần nhất.
     - `/send <đường_dẫn>`: kiểm tra file tồn tại trên máy và gọi `tcp_layer.send_file(...)`.
     - `/status <trạng_thái>`: gọi `state.set_my_status(...)` (vd: `online`, `busy`, `away`).
     - `/leave` (alias `/back`), `/help` và `/quit` (gọi `state.close_all()` để tắt app sạch sẽ).
  7. **Tự kiểm thử độc lập:** Test UDP với 2 terminal khác cổng TCP (`--port 5000`, `--port 6000`) và giả lập peer trong `state.peers` để test UI trước khi ghép với TCP.
