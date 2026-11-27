"""Tầng Truyền tải dữ liệu (TCP Layer).

Phụ trách: Thành viên 1 / Lead (nhánh `feat/tcp-core`)
"""

import socket
from state import ChatState, PeerKey


def tcp_acceptor(state: ChatState) -> None:
    """Luồng mở cổng TCP riêng của Peer để đón kết nối mới từ các Peer khác.

    TODO (Thành viên 1):
    1. Tạo TCP socket (AF_INET, SOCK_STREAM), bật SO_REUSEADDR, bind ("0.0.0.0", state.my_tcp_port), listen().
    2. Đặt `settimeout(1.0)` để dừng sạch khi `state.running` bị clear.
    3. Với mỗi kết nối mới: tạo luồng `tcp_receiver` chạy nền.
    """
    raise NotImplementedError("TODO: Thành viên 1 cài đặt tcp_acceptor")


def tcp_receiver(sock: socket.socket, peer_key: PeerKey, state: ChatState) -> None:
    """Luồng đọc dữ liệu liên tục từ một kết nối TCP và tách gói MSG / FILE.

    TODO (Thành viên 1):
    1. Đọc header đến dấu `|` để xác định loại gói (`MSG` hoặc `FILE`) và kích thước payload.
    2. Đọc đủ số byte payload từ stream (viết helper `recv_exact(sock, n)`).
    3. Nếu là `MSG`: gọi `state.add_message(...)` và in ra màn hình nếu đang chat với peer này (hoặc báo unread).
    4. Nếu là `FILE`: lưu dữ liệu vào thư mục `received_files/` và thông báo cho người dùng.
    """
    raise NotImplementedError("TODO: Thành viên 1 cài đặt tcp_receiver")


def ensure_connection(peer_key: PeerKey, state: ChatState) -> socket.socket:
    """Lấy socket TCP đang mở tới `peer_key`, hoặc chủ động kết nối mới nếu chưa có."""
    raise NotImplementedError("TODO: Thành viên 1 cài đặt ensure_connection")


def send_text_message(peer_key: PeerKey, text: str, state: ChatState) -> None:
    """Đóng gói và gửi tin nhắn văn bản qua TCP tới `peer_key`."""
    raise NotImplementedError("TODO: Thành viên 1 cài đặt send_text_message")


def send_file(peer_key: PeerKey, filepath: str, state: ChatState) -> None:
    """Tạo luồng riêng (File Sender Thread) để đọc từng mảnh file và gửi qua TCP."""
    raise NotImplementedError("TODO: Thành viên 1 cài đặt send_file")
