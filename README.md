# ChatSocket — P2P LAN Chat

Ứng dụng chat ngang hàng (Peer-to-Peer) trong mạng LAN qua dòng lệnh, sử dụng **UDP Broadcast** để khám phá thiết bị và **TCP Socket** để truyền tin nhắn / tập tin.

## Cấu trúc dự án

```text
ChatSocket/
├── lanchat.py         # Điểm chạy chính (khởi tạo State, các luồng nền & UI)
├── state.py           # Bộ nhớ dùng chung (Shared State) & threading.Lock
├── protocol.py        # Quy chuẩn gói tin (HELLO, MSG, FILE) & hằng số
├── udp_layer.py       # Tầng khám phá mạng (UDP Broadcaster & Listener - Port 9999)
├── tcp_layer.py       # Tầng truyền tải (TCP Acceptor, Receiver & File Sender)
├── ui.py              # Giao diện Console (prompt_toolkit & patch_stdout)
└── requirements.txt   # Thư viện phụ thuộc
```

## Phân công nhóm (3 thành viên)

| Thành viên | Nhánh Git | File phụ trách | Nhiệm vụ chính |
| :--- | :--- | :--- | :--- |
| **Người 1 (Lead)** | `feat/tcp-core` | `state.py`, `protocol.py`, `tcp_layer.py`, `lanchat.py` | Đồng bộ hóa `Lock`, TCP Acceptor/Receiver, framing `MSG`/`FILE`, gửi file đa luồng |
| **Người 2** | `feat/udp-discovery` | `udp_layer.py` | Gửi `HELLO` broadcast mỗi 3s (port 9999), lắng nghe & timeout peer sau 10s |
| **Người 3** | `feat/console-ui` | `ui.py` | Giao diện `prompt_toolkit`, xử lý lệnh `/list`, `/chat`, `/send`, `/status`, `/quit` |

## Cài đặt & Chạy thử

```bash
pip install -r requirements.txt
python lanchat.py
```

## Quy trình làm việc với Git

1. Lấy code mới nhất từ `main`:
   ```bash
   git checkout main
   git pull origin main
   ```
2. Tạo/chuyển sang nhánh của mình (ví dụ Người 2):
   ```bash
   git checkout -b feat/udp-discovery
   ```
3. Commit và đẩy lên GitHub:
   ```bash
   git add .
   git commit -m "feat(udp): implement broadcaster and listener"
   git push -u origin feat/udp-discovery
   ```
4. Mở **Pull Request** trên GitHub để Lead review và merge vào `main`.
