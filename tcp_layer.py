"""Tầng Truyền tải dữ liệu (TCP Layer)."""

import os
import socket
import threading
from typing import Optional, Tuple

import protocol
from state import ChatState, PeerKey


def _recv_until_pipe(sock: socket.socket) -> Optional[str]:
    """Đọc từng byte trên TCP stream cho tới khi gặp dấu `|`."""
    buf = bytearray()
    while True:
        chunk = sock.recv(1)
        if not chunk:
            return None
        if chunk == b"|":
            return buf.decode(protocol.ENCODING, errors="replace")
        buf.extend(chunk)


def _recv_exact(sock: socket.socket, num_bytes: int) -> Optional[bytes]:
    """Đọc đủ chính xác `num_bytes` từ TCP stream."""
    buf = bytearray()
    while len(buf) < num_bytes:
        chunk = sock.recv(min(protocol.BUFFER_SIZE, num_bytes - len(buf)))
        if not chunk:
            return None
        buf.extend(chunk)
    return bytes(buf)


def _unique_save_path(directory: str, filename: str) -> str:
    """Tránh ghi đè nếu file nhận về bị trùng tên."""
    os.makedirs(directory, exist_ok=True)
    safe_name = os.path.basename(filename) or "received_file"
    base, ext = os.path.splitext(safe_name)
    candidate = os.path.join(directory, safe_name)
    counter = 1
    while os.path.exists(candidate):
        candidate = os.path.join(directory, f"{base}_{counter}{ext}")
        counter += 1
    return candidate


def _recv_ident_fields(sock: socket.socket) -> Optional[Tuple[str, str, int]]:
    """Đọc 3 trường `<uid>|<name>|<tcp_port>|` của gói IDENT hoặc FIDENT."""
    peer_uid = _recv_until_pipe(sock)
    peer_name = _recv_until_pipe(sock)
    port_str = _recv_until_pipe(sock)
    if peer_uid is None or peer_name is None or port_str is None:
        return None
    try:
        return peer_uid.strip(), peer_name, int(port_str)
    except ValueError:
        return None


def tcp_acceptor(state: ChatState) -> None:
    """Luồng mở cổng TCP riêng của Peer để đón kết nối mới từ các Peer khác."""
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind(("0.0.0.0", state.my_tcp_port))
    server_sock.listen(16)
    server_sock.settimeout(1.0)

    try:
        while state.running.is_set():
            try:
                client_sock, (remote_ip, remote_port) = server_sock.accept()
                initial_key: PeerKey = (remote_ip, remote_port)
                t = threading.Thread(
                    target=tcp_receiver,
                    args=(client_sock, initial_key, state),
                    daemon=True,
                )
                t.start()
            except socket.timeout:
                continue
            except OSError:
                break
    finally:
        server_sock.close()


def tcp_receiver(
    sock: socket.socket,
    initial_key: PeerKey,
    state: ChatState,
    is_chat_conn: bool = True,
) -> None:
    """Luồng đọc dữ liệu liên tục từ một kết nối TCP và tách gói IDENT / FIDENT / MSG / FILE."""
    peer_key: PeerKey = initial_key
    remote_ip = initial_key[0]

    try:
        while state.running.is_set():
            packet_type = _recv_until_pipe(sock)
            if packet_type is None:
                break

            if packet_type == protocol.PREFIX_IDENT:
                ident = _recv_ident_fields(sock)
                if ident is None:
                    break
                peer_uid, peer_name, listening_port = ident
                state.update_peer(remote_ip, listening_port, peer_name, "online", uid=peer_uid)
                peer_key = state.find_peer_by_uid(peer_uid) or (remote_ip, listening_port)
                is_chat_conn = True
                state.register_connection(peer_key, sock)

            elif packet_type == protocol.PREFIX_FIDENT:
                ident = _recv_ident_fields(sock)
                if ident is None:
                    break
                peer_uid, _, listening_port = ident
                peer_key = state.find_peer_by_uid(peer_uid) or (remote_ip, listening_port)
                is_chat_conn = False

            elif packet_type == protocol.PREFIX_MSG:
                len_str = _recv_until_pipe(sock)
                if len_str is None:
                    break
                payload = _recv_exact(sock, int(len_str))
                if payload is None:
                    break
                text = payload.decode(protocol.ENCODING, errors="replace")
                sender_name = state.get_peer_name(peer_key)
                is_active, unread = state.add_message(peer_key, sender_name, text, is_me=False)
                if is_active:
                    print(f"\n[{sender_name}]: {text}")
                else:
                    print(f"\n[*] Tin nhắn mới từ {sender_name} ({unread} chưa đọc). Gõ /chat {sender_name} để xem.")

            elif packet_type == protocol.PREFIX_FILE:
                filename = _recv_until_pipe(sock)
                size_str = _recv_until_pipe(sock)
                if filename is None or size_str is None:
                    break
                file_size = int(size_str)
                save_path = _unique_save_path(protocol.RECEIVED_DIR, filename)

                remaining = file_size
                aborted = False
                try:
                    with open(save_path, "wb") as f:
                        while remaining > 0:
                            chunk = sock.recv(min(protocol.BUFFER_SIZE, remaining))
                            if not chunk:
                                aborted = True
                                break
                            f.write(chunk)
                            remaining -= len(chunk)
                except OSError:
                    aborted = True

                if aborted:
                    if os.path.exists(save_path):
                        try:
                            os.remove(save_path)
                        except OSError:
                            pass
                    print(f"\n[!] Nhận file '{os.path.basename(save_path)}' bị gián đoạn, đã xóa phần file lỗi.")
                    break

                sender_name = state.get_peer_name(peer_key)
                notice = f"[Đã gửi file: {os.path.basename(save_path)} ({file_size} bytes) -> {save_path}]"
                is_active, unread = state.add_message(peer_key, sender_name, notice, is_me=False)
                if is_active:
                    print(f"\n[{sender_name}] {notice}")
                else:
                    print(f"\n[*] {sender_name} đã gửi file '{os.path.basename(save_path)}' ({unread} chưa đọc).")

    except (OSError, ValueError):
        pass
    finally:
        if is_chat_conn:
            removed = state.remove_connection(peer_key, expected_sock=sock)
            if removed and state.running.is_set():
                peer_name = state.get_peer_name(peer_key)
                print(f"\n[*] {peer_name} ({peer_key[0]}:{peer_key[1]}) đã đóng kết nối TCP.")
                if state.get_current_chat() == peer_key:
                    state.set_current_chat(None)
                    print("[*] Đã quay về màn hình chính.")
        try:
            sock.close()
        except OSError:
            pass


def ensure_connection(peer_key: PeerKey, state: ChatState) -> socket.socket:
    """Lấy socket TCP đang mở tới `peer_key`, hoặc chủ động kết nối mới nếu chưa có."""
    existing = state.get_connection(peer_key)
    if existing is not None:
        return existing

    ip, port = peer_key
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(5.0)
    sock.connect((ip, port))
    sock.settimeout(None)

    my_name, my_port, _ = state.get_identity()
    sock.sendall(protocol.build_ident(my_name, my_port, uid=state.my_uid))

    state.register_connection(peer_key, sock)
    threading.Thread(
        target=tcp_receiver,
        args=(sock, peer_key, state),
        daemon=True,
    ).start()
    return sock


def send_text_message(peer_key: PeerKey, text: str, state: ChatState) -> None:
    """Đóng gói và gửi tin nhắn văn bản qua TCP tới `peer_key`."""
    packet = protocol.build_msg_packet(text)
    send_lock = state.get_send_lock(peer_key)
    with send_lock:
        sock = ensure_connection(peer_key, state)
        try:
            sock.sendall(packet)
        except OSError:
            state.remove_connection(peer_key, expected_sock=sock)
            sock = ensure_connection(peer_key, state)
            sock.sendall(packet)


def send_file(peer_key: PeerKey, filepath: str, state: ChatState) -> None:
    """Tạo luồng và kết nối TCP riêng (File Sender Thread) để gửi file không chặn chat."""
    def _worker() -> None:
        filename = os.path.basename(filepath)
        file_size = os.path.getsize(filepath)
        my_name, my_port, _ = state.get_identity()
        ip, port = peer_key
        file_sock: Optional[socket.socket] = None

        try:
            file_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            file_sock.settimeout(5.0)
            file_sock.connect((ip, port))
            file_sock.settimeout(None)

            file_sock.sendall(protocol.build_file_ident(my_name, my_port, uid=state.my_uid))
            file_sock.sendall(protocol.build_file_header(filename, file_size))

            sent_bytes = 0
            next_milestone = 20
            with open(filepath, "rb") as f:
                while True:
                    chunk = f.read(protocol.BUFFER_SIZE)
                    if not chunk:
                        break
                    file_sock.sendall(chunk)
                    sent_bytes += len(chunk)
                    if file_size > 0:
                        percent = int(sent_bytes * 100 / file_size)
                        if percent >= next_milestone and next_milestone < 100:
                            print(f"\n[*] Đang gửi '{filename}': {percent}%")
                            while next_milestone <= percent:
                                next_milestone += 20

            peer_name = state.get_peer_name(peer_key)
            state.add_message(peer_key, my_name, f"[Đã gửi file: {filename} ({file_size} bytes)]", is_me=True)
            print(f"\n[*] Đang gửi '{filename}': 100% — Hoàn tất gửi tới {peer_name}.")
        except OSError as exc:
            print(f"\n[!] Lỗi khi gửi file '{filename}': {exc}")
        finally:
            if file_sock is not None:
                try:
                    file_sock.close()
                except OSError:
                    pass

    threading.Thread(target=_worker, name=f"FileSender-{os.path.basename(filepath)}", daemon=True).start()
