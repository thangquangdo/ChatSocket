"""Quy chuẩn giao thức tầng ứng dụng và các hằng số dùng chung."""

import os
from typing import Optional, Tuple

# Cấu hình mạng mặc định
UDP_PORT = 9999
DEFAULT_TCP_PORT = 5000
BROADCAST_IP = "255.255.255.255"
BROADCAST_INTERVAL = 3.0   # Giây: chu kỳ gửi gói HELLO
PEER_TIMEOUT = 10.0        # Giây: thời gian im lặng tối đa trước khi coi là offline
BUFFER_SIZE = 4096
ENCODING = "utf-8"
RECEIVED_DIR = os.path.join(os.path.expanduser("~"), "Downloads")

# Tiền tố gói tin
PREFIX_HELLO = "HELLO"
PREFIX_IDENT = "IDENT"
PREFIX_FIDENT = "FIDENT"
PREFIX_MSG = "MSG"
PREFIX_FILE = "FILE"


def build_hello(name: str, tcp_port: int, status: str = "online", uid: str = "") -> bytes:
    """Đóng gói bản tin khám phá UDP: HELLO|<uid>|<tên>|<tcp_port>|<trạng_thái>."""
    safe_uid = uid.replace("|", "_").strip()
    safe_name = name.replace("|", "_").strip() or "Anonymous"
    safe_status = status.replace("|", "_").strip() or "online"
    payload = f"{PREFIX_HELLO}|{safe_uid}|{safe_name}|{tcp_port}|{safe_status}"
    return payload.encode(ENCODING)


def parse_hello(data: bytes) -> Optional[Tuple[str, str, int, str]]:
    """Giải mã gói tin HELLO. Trả về (uid, name, tcp_port, status) hoặc None nếu sai định dạng."""
    try:
        text = data.decode(ENCODING).strip()
        parts = text.split("|", 4)
        if len(parts) != 5 or parts[0] != PREFIX_HELLO:
            return None
        uid = parts[1].strip()
        name = parts[2]
        tcp_port = int(parts[3])
        status = parts[4]
        if not uid:
            return None
        return uid, name, tcp_port, status
    except (UnicodeDecodeError, ValueError):
        return None


def _build_ident_packet(prefix: str, name: str, tcp_port: int, uid: str = "") -> bytes:
    """Đóng gói bản tin định danh TCP: <PREFIX>|<uid>|<tên>|<tcp_port>|."""
    safe_uid = uid.replace("|", "_").strip()
    safe_name = name.replace("|", "_").strip() or "Anonymous"
    return f"{prefix}|{safe_uid}|{safe_name}|{tcp_port}|".encode(ENCODING)


def build_ident(name: str, tcp_port: int, uid: str = "") -> bytes:
    """Đóng gói bản tin định danh khi mới mở kết nối TCP chat: IDENT|<uid>|<tên>|<tcp_port>|."""
    return _build_ident_packet(PREFIX_IDENT, name, tcp_port, uid)


def build_file_ident(name: str, tcp_port: int, uid: str = "") -> bytes:
    """Đóng gói bản tin định danh cho kết nối truyền file riêng: FIDENT|<uid>|<tên>|<tcp_port>|."""
    return _build_ident_packet(PREFIX_FIDENT, name, tcp_port, uid)


def build_msg_packet(text: str) -> bytes:
    """Đóng gói tin nhắn TCP: MSG|<độ_dài_byte>|<nội_dung>."""
    body = text.encode(ENCODING)
    header = f"{PREFIX_MSG}|{len(body)}|".encode(ENCODING)
    return header + body


def build_file_header(filename: str, file_size: int) -> bytes:
    """Đóng gói phần header truyền file TCP: FILE|<tên_file>|<kích_thước>|."""
    safe_filename = filename.replace("|", "_")
    return f"{PREFIX_FILE}|{safe_filename}|{file_size}|".encode(ENCODING)
