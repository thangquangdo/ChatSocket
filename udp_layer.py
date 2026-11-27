"""Tầng Khám phá mạng (UDP Layer - Port 9999).

Phụ trách: Thắng / Lead (nhánh `feat/udp-discovery`)
"""

from state import ChatState


def udp_broadcaster(state: ChatState) -> None:
    """Luồng phát gói tin HELLO mỗi 3 giây tới 255.255.255.255:9999.

    TODO (Thành viên 2):
    1. Tạo UDP socket (AF_INET, SOCK_DGRAM) và bật SO_BROADCAST.
    2. Trong vòng lặp `while state.running.is_set():`:
       - Lấy (name, tcp_port, status) từ `state.get_identity()`.
       - Đóng gói bằng `protocol.build_hello(name, tcp_port, status)`.
       - Gửi tới (protocol.BROADCAST_IP, protocol.UDP_PORT).
       - Ngủ `protocol.BROADCAST_INTERVAL` giây (nên dùng `state.running.wait(timeout=...)` để thoát nhanh khi tắt app).
    """
    raise NotImplementedError("TODO: Thành viên 2 cài đặt udp_broadcaster")


def udp_listener(state: ChatState) -> None:
    """Luồng lắng nghe gói tin HELLO trên cổng 9999 và dọn dẹp peer offline sau 10s.

    TODO (Thành viên 2):
    1. Tạo UDP socket, bật SO_REUSEADDR, bind ("0.0.0.0", protocol.UDP_PORT).
    2. Đặt `sock.settimeout(1.0)` để vòng lặp kiểm tra được `state.running.is_set()` và timeout peer.
    3. Khi nhận được gói tin:
       - Giải mã bằng `protocol.parse_hello(data)`.
       - Bỏ qua gói tin của chính mình (cùng IP máy hiện tại và cùng `my_tcp_port`).
       - Gọi `state.update_peer(sender_ip, tcp_port, name, status)`.
    4. Mỗi vòng lặp gọi `state.remove_stale_peers(protocol.PEER_TIMEOUT)` và in thông báo nếu có peer vừa offline.
    """
    raise NotImplementedError("TODO: Thành viên 2 cài đặt udp_listener")
