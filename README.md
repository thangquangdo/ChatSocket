# ChatSocket — P2P LAN Chat

Ứng dụng chat ngang hàng (Peer-to-Peer) trong mạng LAN qua dòng lệnh, sử dụng **UDP Broadcast** để khám phá thiết bị và **TCP Socket** để truyền tin nhắn / tập tin.

## Cấu trúc dự án

```text
ChatSocket/
├── lanchat.py         # Điểm chạy chính (khởi tạo State, các luồng nền & UI)
├── state.py           # Bộ nhớ dùng chung (Shared State) & threading.Lock
├── protocol.py        # Quy chuẩn gói tin (HELLO, IDENT, FIDENT, MSG, FILE) & hằng số
├── udp_layer.py       # Tầng khám phá mạng (UDP Broadcaster & Listener - Port 9999)
├── tcp_layer.py       # Tầng truyền tải (TCP Acceptor, Receiver & File Sender riêng luồng)
├── ui.py              # Giao diện Console (prompt_toolkit & patch_stdout)
└── requirements.txt   # Thư viện phụ thuộc
```

## Cài đặt & Chạy thử

```bash
pip install -r requirements.txt
python lanchat.py
```

### 1. Chạy thử trên 1 máy (2 cửa sổ Terminal)

**Terminal 1 (Peer A - Quan, cổng TCP 5000):**
```bash
python lanchat.py --name Quan --port 5000
```

**Terminal 2 (Peer B - Minh, cổng TCP 6000):**
```bash
python lanchat.py --name Minh --port 6000
```

Đợi tối đa 3 giây để 2 Peer tự tìm thấy nhau qua UDP Broadcast (cổng `9999`), sau đó gõ `/list`, `/chat Minh` (hoặc `/chat 1`), nhập tin nhắn hoặc `/send <đường_dẫn_file>`.

### 2. Kiểm thử trên 2–3 máy chung mạng LAN/Wi-Fi

1. Kết nối tất cả các máy vào **cùng một mạng Wi-Fi hoặc LAN** (tránh bật VPN hoặc mạng Guest bị chặn giao tiếp nội bộ).
2. Trên mỗi máy chạy:
   ```bash
   python lanchat.py --name <Tên_bạn> --port 5000
   ```
3. Đợi khoảng 3 giây để các máy tự phát hiện nhau qua UDP `9999`, dùng `/list` để kiểm tra danh sách online.

### 3. Điều kiện Windows Firewall

Để nhận được gói tin UDP Broadcast (`9999`) và kết nối TCP giữa các máy khác nhau trên Windows:
- Khi Windows Firewall hiện hộp thoại **Windows Security Alert** ở lần chạy đầu tiên, hãy tích chọn cả **Private networks** và **Public networks** rồi bấm **Allow access**.
- Nếu lỡ bấm Cancel hoặc không thấy peer từ máy khác: vào **Windows Defender Firewall → Allow an app or feature through Windows Defender Firewall**, tìm `python.exe` và bật cho phép trên mạng đang dùng (hoặc mở cổng inbound UDP `9999` và TCP `5000`).

## Các lệnh hỗ trợ

- `/list` — Xem danh sách người dùng đang online (có đánh số thứ tự) và số tin chưa đọc.
- `/chat <tên|số>` — Kết nối TCP và mở khung chat với một người (theo tên, số thứ tự trong `/list`, hoặc `ip:port`).
- `/send <đường_dẫn>` — Gửi file cho người đang chat (mở kết nối & luồng riêng, hiển thị `%` tiến độ, không chặn chat).
- `/status <online|away>` — Đổi trạng thái của bạn (`online` hoặc `away`).
- `/leave` — Rời khung chat hiện tại (hỗ trợ alias `/back`).
- `/help` — Xem hướng dẫn lệnh.
- `/quit` — Thoát ứng dụng.

## Cách xác nhận file đã nhận

- Khi bên gửi truyền xong, console bên nhận sẽ in thông báo kèm **tên file, kích thước (bytes) và đường dẫn lưu đầy đủ**.
- File nhận về được lưu mặc định vào thư mục `Downloads` của người dùng (`~/Downloads`, cấu hình qua `RECEIVED_DIR` trong `protocol.py`). Nếu trùng tên, hệ thống tự động thêm hậu tố `_1`, `_2`... để tránh ghi đè.
- Nếu quá trình truyền bị ngắt giữa chừng, phần file tải dở sẽ **tự động bị xóa** và có thông báo lỗi trên màn hình.

## Lỗi thường gặp & Cách khắc phục

- **Không thấy máy khác trong `/list`:** Kiểm tra lại Windows Firewall, tắt VPN/card mạng ảo (VMware, VirtualBox, WSL) nếu cần, hoặc đảm bảo các máy cùng subnet LAN/Wi-Fi.
- **Lỗi `Address already in use` khi chạy nhiều cửa sổ trên 1 máy:** Mỗi terminal phải truyền một cổng TCP khác nhau qua `--port` (ví dụ `5000`, `6000`, `7000`).
- **Peer bị báo offline sau 10 giây:** Khi một máy tắt app hoặc mất mạng quá `10` giây không phát `HELLO`, danh sách sẽ tự xóa peer đó (timeout).
- **Không gõ được tiếng Việt hoặc mất thư viện `prompt_toolkit`:** Chạy `pip install -r requirements.txt` đúng môi trường Python đang dùng.
