# ChatSocket — ProjectFinal (Phiên bản hoàn thiện 100%)

Đây là phiên bản tham khảo hoàn chỉnh của ứng dụng P2P LAN Chat, giữ nguyên cấu trúc 4 tầng từ bộ khung gốc.

## Cách chạy thử trên 1 máy (2 cửa sổ Terminal)

**Terminal 1 (Peer A - Quan, cổng TCP 5000):**
```bash
cd ProjectFinal
python lanchat.py --name Quan --port 5000
```

**Terminal 2 (Peer B - Minh, cổng TCP 6000):**
```bash
cd ProjectFinal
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
