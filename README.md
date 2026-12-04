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
| **Thắng (Lead)** | `feat/core` | `state.py`, `lanchat.py` | Giữ ổn định khung lõi & đồng bộ `Lock`, điều phối nhóm, review & merge PR |
| **Thành** | `feat/tcp-core` | `protocol.py`, `tcp_layer.py` | Chuẩn hóa gói tin (`HELLO`/`MSG`/`FILE`), toàn bộ tầng TCP (gửi file đa luồng), kiểm thử & báo cáo |
| **Vinh** | `feat/ui-udp` | `udp_layer.py`, `ui.py` | Tầng UDP (`HELLO` 3s, timeout 10s), giao diện `prompt_toolkit`, xử lý lệnh `/list`, `/chat`, `/send`, `/status`, `/quit` |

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
2. Tạo/chuyển sang nhánh của mình (ví dụ Thành làm TCP):
   ```bash
   git checkout -b feat/tcp-core
   ```
3. Commit và đẩy lên GitHub:
   ```bash
   git add .
   git commit -m "feat(tcp): implement tcp acceptor and message framing"
   git push -u origin feat/tcp-core
   ```
4. Mở **Pull Request** trên GitHub để Lead review và merge vào `main`.
