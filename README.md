# ChatSocket — P2P LAN Chat

Ứng dụng chat ngang hàng (Peer-to-Peer) trong mạng LAN qua dòng lệnh, sử dụng **UDP Broadcast** để khám phá thiết bị và **TCP Socket** để truyền tin nhắn / tập tin.

## Cấu trúc dự án

```text
ChatSocket/
├── lanchat.py         # Điểm chạy chính (khởi tạo State, các luồng nền & UI)
├── state.py           # Bộ nhớ dùng chung (Shared State) & threading.Lock
├── protocol.py        # Quy chuẩn gói tin (HELLO, IDENT, MSG, FILE) & hằng số
├── udp_layer.py       # Tầng khám phá mạng (UDP Broadcaster & Listener - Port 9999)
├── tcp_layer.py       # Tầng truyền tải (TCP Acceptor, Receiver & File Sender)
├── ui.py              # Giao diện Console (prompt_toolkit & patch_stdout)
└── requirements.txt   # Thư viện phụ thuộc
```

## Cài đặt & Chạy thử

```bash
pip install -r requirements.txt
python lanchat.py
```

### Chạy thử trên 1 máy (2 cửa sổ Terminal)

**Terminal 1 (Peer A - Quan, cổng TCP 5000):**
```bash
python lanchat.py --name Quan --port 5000
```

**Terminal 2 (Peer B - Minh, cổng TCP 6000):**
```bash
python lanchat.py --name Minh --port 6000
```

Đợi tối đa 3 giây để 2 Peer tự tìm thấy nhau qua UDP Broadcast (cổng `9999`), sau đó gõ `/list`, `/chat Minh`, nhập tin nhắn hoặc `/send <đường_dẫn_file>`.

## Các lệnh hỗ trợ

- `/list` — Xem danh sách người dùng đang online và số tin chưa đọc.
- `/chat <tên>` — Mở khung chat với một người (và xem lại lịch sử).
- `/send <đường_dẫn>` — Gửi file cho người đang chat (chạy ngầm, không chặn chat).
- `/status <trạng_thái>` — Đổi trạng thái của bạn (vd: `online`, `busy`, `away`).
- `/back` — Rời khung chat hiện tại.
- `/help` — Xem hướng dẫn lệnh.
- `/quit` — Thoát ứng dụng.

## Phân công nhóm (3 thành viên)

| Thành viên | Nhánh Git | File phụ trách | Nhiệm vụ chính |
| :--- | :--- | :--- | :--- |
| **Thắng (Lead)** | `feat/core` | `state.py`, `lanchat.py` | Giữ ổn định khung lõi & đồng bộ `Lock`, điều phối nhóm, review & merge PR |
| **Thành** | `feat/tcp-core` | `protocol.py`, `tcp_layer.py` | Chuẩn hóa gói tin (`HELLO`/`MSG`/`FILE`), toàn bộ tầng TCP (gửi file đa luồng), kiểm thử & báo cáo |
| **Vinh** | `feat/ui-udp` | `udp_layer.py`, `ui.py` | Tầng UDP (`HELLO` 3s, timeout 10s), giao diện `prompt_toolkit`, xử lý lệnh `/list`, `/chat`, `/send`, `/status`, `/quit` |
