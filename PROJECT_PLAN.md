# Phân Công Nhiệm Vụ Dự Án ChatSocket (P2P LAN Chat)

| Thành viên | Nhánh Git | File phụ trách | Nhiệm vụ chính |
| :--- | :--- | :--- | :--- |
| **Thắng (Lead)** | `feat/core` | `state.py`, `lanchat.py` | Giữ ổn định khung lõi & đồng bộ `Lock`, điều phối nhóm, review & merge PR |
| **Thành** | `feat/tcp-core` | `protocol.py`, `tcp_layer.py` | Chuẩn hóa gói tin (`HELLO`/`MSG`/`FILE`), toàn bộ tầng TCP (gửi file đa luồng), kiểm thử & báo cáo |
| **Vinh** | `feat/ui-udp` | `udp_layer.py`, `ui.py` | Tầng UDP (`HELLO` 3s, timeout 10s), giao diện `prompt_toolkit`, xử lý lệnh `/list`, `/chat`, `/send`, `/status`, `/leave`, `/quit` |

## Thắng (Lead — Kiến trúc lõi & Điều phối nhóm)
- **Nhánh Git:** `feat/core`
- **File phụ trách:** `state.py`, `lanchat.py`
- **Mục tiêu:** Đảm bảo bộ nhớ dùng chung an toàn đa luồng, giữ ổn định luồng khởi động ứng dụng và điều phối ghép code toàn nhóm.
- **Nhiệm vụ cụ thể:**
  1. **Giữ ổn định phần lõi:** Quản lý `ChatState` trong `state.py` (dùng `threading.Lock` bảo vệ `peers`, `messages`, `unread`, `connections`) và điểm chạy chính `lanchat.py`.
  2. **Hỗ trợ tích hợp giữa các tầng:** Đảm bảo interface giữa `state.py`, `udp_layer.py`, `tcp_layer.py` và `ui.py` khớp nhau khi ghép nhánh.
  3. **Quản lý GitHub & Ghép code:** Review Pull Request của Thành và Vinh, xử lý merge conflict, tổ chức test End-to-End giữa nhiều máy chung Wi-Fi/LAN.

## Thành (Giao thức gói tin, Tầng Truyền tải TCP & Kiểm thử / Báo cáo)
- **Nhánh Git:** `feat/tcp-core`
- **File phụ trách:** `protocol.py`, `tcp_layer.py`
- **Mục tiêu:** Chịu trách nhiệm toàn bộ quy chuẩn đóng gói dữ liệu, truyền tải tin nhắn/tập tin tin cậy qua TCP và tổng hợp kiểm thử/báo cáo cuối kỳ.
- **Nhiệm vụ cụ thể:**
  1. **Quản lý & hoàn thiện `protocol.py`:**
     - Chốt các hằng số mạng (`UDP_PORT = 9999`, `DEFAULT_TCP_PORT = 5000`, `BROADCAST_INTERVAL = 3.0`, `PEER_TIMEOUT = 10.0`, `BUFFER_SIZE = 4096`).
     - Duy trì/bổ sung các hàm đóng gói & giải mã gói tin: `build_hello`, `parse_hello` (cho tầng UDP) và `build_msg_packet`, `build_file_header` (và gói định danh `IDENT` / `FIDENT` khi kết nối TCP).
  2. **Hoàn thiện `tcp_acceptor(state)` & `ensure_connection(peer_key, state)` (`tcp_layer.py`):** Mở cổng TCP riêng lắng nghe kết nối đến và tái sử dụng/tạo mới kết nối TCP tới peer khác.
  3. **Xử lý stream byte TCP (`_recv_exact`):** Viết hàm đọc chính xác `N` bytes từ socket để tránh lỗi cắt gói hoặc dính gói khi mạng chậm hay gửi liên tiếp.
  4. **Hoàn thiện `tcp_receiver(...)` (`tcp_layer.py`):** Bóc tách header `MSG` (lưu vào `state.add_message(...)`, in thẳng nếu đang mở đúng khung chat hoặc tăng unread và báo `[*]`) và `FILE` (đọc đủ kích thước file và lưu vào thư mục `Downloads` mặc định, tránh ghi đè nếu trùng tên, xóa file lỗi nếu bị gián đoạn).
  5. **Hoàn thiện `send_text_message(...)` & `send_file(...)` (`tcp_layer.py`):** Đảm bảo gửi file chạy trên Thread & kết nối riêng đọc từng chunk `4096` bytes để không làm đơ giao diện chat chính.
  6. **Tự kiểm thử độc lập:** Test gửi/nhận tin nhắn có dấu tiếng Việt, ký tự `|` và gửi file giữa 2 terminal (`127.0.0.1:5000` và `127.0.0.1:6000`).
  7. **Kiểm thử & Báo cáo:** Viết kịch bản test End-to-End (chat, unread, gửi file lớn, ngắt kết nối 10s), chụp ảnh demo và tổng hợp báo cáo 5–10 trang.

## Vinh (Tầng Khám phá mạng UDP & Giao diện Console UI)
- **Nhánh Git:** `feat/ui-udp`
- **File phụ trách:** `udp_layer.py`, `ui.py`
- **Mục tiêu:** Tự động phát hiện peer trong mạng LAN qua UDP và xây dựng giao diện dòng lệnh mượt mà không bị trôi chữ khi nhận thông báo nền.
- **Nhiệm vụ cụ thể:**
  1. **Tìm hiểu kỹ thuật UDP (`udp_layer.py`):** `socket.SOCK_DGRAM`, `SO_BROADCAST`, `SO_REUSEADDR` và cách lọc IP cục bộ để tránh tự nhận gói tin của chính mình.
  2. **Hoàn thiện `udp_broadcaster(state)` (`udp_layer.py`):** Cứ mỗi `3.0` giây gọi `state.get_identity()`, đóng gói bằng `protocol.build_hello(...)` và phát tới `255.255.255.255:9999` (qua các interface IPv4 cục bộ).
  3. **Hoàn thiện `udp_listener(state)` (`udp_layer.py`):** Lắng nghe cổng `9999`, giải mã bằng `protocol.parse_hello(...)`, bỏ qua gói của chính máy mình, gọi `state.update_peer(...)` khi có máy online và `state.remove_stale_peers(10.0)` để đánh dấu offline sau 10 giây không phản hồi.
  4. **Tìm hiểu thư viện `prompt_toolkit` (`ui.py`):** Nắm cách dùng `PromptSession` và `patch_stdout` để giữ dòng nhập `>` cố định ở đáy màn hình.
  5. **Hoàn thiện vòng lặp nhập liệu `run_ui(state)` (`ui.py`):** Phân biệt văn bản thường (gửi tin nhắn tới `current_chat` qua `tcp_layer.send_text_message`) và lệnh điều khiển bắt đầu bằng `/`.
  6. **Cài đặt đầy đủ các lệnh (`ui.py`):**
     - `/list`: gọi `state.get_online_peers()` và in danh sách peer đang online đánh số thứ tự kèm trạng thái, IP/Port và số tin chưa đọc.
     - `/chat <tên|số>`: gọi `state.find_peer_by_name(...)` -> kết nối TCP qua `ensure_connection(...)` -> `state.set_current_chat(peer_key)` và in lại lịch sử tin nhắn gần nhất.
     - `/send <đường_dẫn>`: kiểm tra file tồn tại trên máy và gọi `tcp_layer.send_file(...)`.
     - `/status <online|away>`: gọi `state.set_my_status(...)`.
     - `/leave` (alias `/back`), `/help` và `/quit` (gọi `state.close_all()` để tắt app sạch sẽ).
  7. **Tự kiểm thử độc lập:** Test UDP với 2 terminal khác cổng TCP (`--port 5000`, `--port 6000`) và giả lập peer trong `state.peers` để test UI trước khi ghép với TCP.
