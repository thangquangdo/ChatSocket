"""Tầng Khám phá mạng (UDP Layer - Port 9999)."""

import socket
from typing import Optional, Set

import protocol
from state import ChatState


def _get_primary_ip() -> Optional[str]:
    """Lấy IPv4 của card mạng chính đang có Default Gateway (tránh card ảo WSL/Hyper-V)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
    except OSError:
        pass
    return None


def _get_local_ips() -> Set[str]:
    """Lấy danh sách các địa chỉ IPv4 cục bộ của máy để lọc gói HELLO của chính mình."""
    ips: Set[str] = {"127.0.0.1"}
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ips.add(info[4][0])
    except OSError:
        pass

    primary = _get_primary_ip()
    if primary:
        ips.add(primary)
    return ips


def _broadcast_packet(packet: bytes) -> None:
    """Ưu tiên phát HELLO qua card mạng chính; chỉ quét các card khác khi offline."""
    primary = _get_primary_ip()
    target_ips = [primary] if primary else [ip for ip in _get_local_ips() if not ip.startswith("127.")]
    if not target_ips:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                sock.sendto(packet, (protocol.BROADCAST_IP, protocol.UDP_PORT))
        except OSError:
            pass
        return

    for ip in target_ips:
        targets = [(protocol.BROADCAST_IP, protocol.UDP_PORT)]
        parts = ip.split(".")
        if len(parts) == 4:
            targets.append((".".join(parts[:3]) + ".255", protocol.UDP_PORT))

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                sock.bind((ip, 0))
                for target in targets:
                    try:
                        sock.sendto(packet, target)
                    except OSError:
                        pass
        except OSError:
            pass


def udp_broadcaster(state: ChatState) -> None:
    """Luồng phát gói tin HELLO mỗi 3 giây tới mạng LAN (UDP Port 9999)."""
    while state.running.is_set():
        name, tcp_port, status = state.get_identity()
        packet = protocol.build_hello(name, tcp_port, status)
        _broadcast_packet(packet)
        state.stop_event.wait(timeout=protocol.BROADCAST_INTERVAL)


def udp_listener(state: ChatState) -> None:
    """Luồng lắng nghe gói tin HELLO trên cổng 9999 và dọn dẹp peer offline sau 10s."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(("0.0.0.0", protocol.UDP_PORT))
    sock.settimeout(1.0)

    local_ips = _get_local_ips()

    try:
        while state.running.is_set():
            try:
                data, (sender_ip, _) = sock.recvfrom(1024)
                parsed = protocol.parse_hello(data)
                if parsed is not None:
                    name, tcp_port, status = parsed
                    _, my_tcp_port, _ = state.get_identity()
                    # Cập nhật lại local_ips nếu máy vừa đổi Wi-Fi / Hotspot
                    if tcp_port == my_tcp_port and sender_ip not in local_ips:
                        local_ips = _get_local_ips()
                    # Bỏ qua gói tin của chính mình (cùng IP máy này và cùng cổng TCP)
                    if not (sender_ip in local_ips and tcp_port == my_tcp_port):
                        is_new = state.update_peer(sender_ip, tcp_port, name, status)
                        if is_new:
                            print(f"\n[*] {name} ({sender_ip}:{tcp_port}) đã online [{status}].")
            except socket.timeout:
                pass
            except OSError:
                break

            removed = state.remove_stale_peers(protocol.PEER_TIMEOUT)
            for (ip, port), name in removed:
                print(f"\n[*] {name} ({ip}:{port}) đã offline (timeout).")
    finally:
        sock.close()
