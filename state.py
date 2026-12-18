"""Bộ nhớ dùng chung (Shared State) được bảo vệ bởi threading.Lock."""

import socket
import threading
import time
import uuid
from typing import Dict, List, Optional, Tuple

PeerKey = Tuple[str, int]  # (ip, tcp_port)


class ChatState:
    """Quản lý trạng thái toàn cục của Peer một cách an toàn đa luồng (thread-safe)."""
    
    def __init__(self, my_name: str, my_tcp_port: int) -> None:
        self.lock = threading.Lock()
        self.running = threading.Event()
        self.running.set()
        self.stop_event = threading.Event()

        self.my_uid = uuid.uuid4().hex[:8]
        self.my_name = my_name
        self.my_tcp_port = my_tcp_port
        self.my_status = "online"

        # {(ip, tcp_port): {"uid": str, "name": str, "status": str, "last_seen": float}}
        self.peers: Dict[PeerKey, dict] = {}
        self.last_listed_peers: List[PeerKey] = []

        # Peer đang mở khung chat hiện tại
        self.current_chat: Optional[PeerKey] = None

        # Lịch sử tin nhắn: {(ip, tcp_port): [{"sender": str, "text": str, "is_me": bool, "time": float}]}
        self.messages: Dict[PeerKey, List[dict]] = {}

        # Bộ đếm tin nhắn chưa đọc: {(ip, tcp_port): int}
        self.unread: Dict[PeerKey, int] = {}

        # Các kết nối TCP đang mở và khóa gửi riêng cho từng kết nối
        self.connections: Dict[PeerKey, socket.socket] = {}
        self.send_locks: Dict[PeerKey, threading.Lock] = {}

    # --- Quản lý thông tin bản thân ---

    def set_my_status(self, status: str) -> None:
        with self.lock:
            self.my_status = status

    def get_identity(self) -> Tuple[str, int, str]:
        with self.lock:
            return self.my_name, self.my_tcp_port, self.my_status

    # --- Quản lý danh sách Peer (Tầng UDP gọi) ---

    def update_peer(self, ip: str, tcp_port: int, name: str, status: str, uid: str = "") -> bool:
        """Cập nhật hoặc thêm peer mới (lọc trùng theo UID nếu cùng máy có nhiều card mạng)."""
        key = (ip, tcp_port)
        now = time.time()
        with self.lock:
            is_new = key not in self.peers
            if is_new and uid:
                for existing_key, info in self.peers.items():
                    if info.get("uid") == uid:
                        info["name"] = name
                        info["status"] = status
                        info["last_seen"] = now
                        return False
            self.peers[key] = {
                "uid": uid,
                "name": name,
                "status": status,
                "last_seen": now,
            }
            return is_new

    def find_peer_by_uid(self, uid: str) -> Optional[PeerKey]:
        """Tìm PeerKey đang lưu ứng với `uid` (nếu có)."""
        if not uid:
            return None
        with self.lock:
            for key, info in self.peers.items():
                if info.get("uid") == uid:
                    return key
        return None

    def remove_stale_peers(self, timeout: float) -> List[Tuple[PeerKey, str]]:
        """Xóa các peer không phản hồi quá `timeout` giây. Trả về danh sách [(key, name)] đã xóa."""
        now = time.time()
        removed: List[Tuple[PeerKey, str]] = []
        with self.lock:
            stale_keys = [
                key for key, info in self.peers.items()
                if now - info["last_seen"] > timeout
            ]
            for key in stale_keys:
                info = self.peers.pop(key)
                removed.append((key, info["name"]))
        return removed

    def get_online_peers(self) -> Dict[PeerKey, dict]:
        with self.lock:
            return {k: dict(v) for k, v in self.peers.items()}

    def set_last_listed_peers(self, keys: List[PeerKey]) -> None:
        with self.lock:
            self.last_listed_peers = list(keys)

    def get_peer_name(self, peer_key: PeerKey) -> str:
        with self.lock:
            info = self.peers.get(peer_key)
            return info["name"] if info else f"{peer_key[0]}:{peer_key[1]}"

    def find_peer_by_name(self, name: str) -> Optional[PeerKey]:
        """Tìm PeerKey theo số thứ tự (/list), tên (không phân biệt hoa thường) hoặc ip:port."""
        target = name.strip()
        with self.lock:
            if target.isdigit():
                idx = int(target) - 1
                ordered = self.last_listed_peers if self.last_listed_peers else list(self.peers.keys())
                if 0 <= idx < len(ordered) and ordered[idx] in self.peers:
                    return ordered[idx]
            target_lower = target.lower()
            for key, info in self.peers.items():
                if info["name"].lower() == target_lower or f"{key[0]}:{key[1]}" == target_lower:
                    return key
        return None

    # --- Quản lý Chat & Unread (Tầng TCP & UI gọi) ---

    def set_current_chat(self, peer_key: Optional[PeerKey]) -> List[dict]:
        """Chuyển sang chat với `peer_key`, xóa bộ đếm unread và trả về lịch sử chat."""
        with self.lock:
            self.current_chat = peer_key
            if peer_key is None:
                return []
            self.unread[peer_key] = 0
            return list(self.messages.get(peer_key, []))

    def get_current_chat(self) -> Optional[PeerKey]:
        with self.lock:
            return self.current_chat

    def get_unread_counts(self) -> Dict[PeerKey, int]:
        with self.lock:
            return dict(self.unread)

    def add_message(self, peer_key: PeerKey, sender: str, text: str, is_me: bool = False) -> Tuple[bool, int]:
        """Lưu tin nhắn vào lịch sử. Trả về (is_active_chat, unread_count)."""
        with self.lock:
            self.messages.setdefault(peer_key, []).append({
                "sender": sender,
                "text": text,
                "is_me": is_me,
                "time": time.time(),
            })
            is_active = self.current_chat == peer_key
            if not is_me and not is_active:
                self.unread[peer_key] = self.unread.get(peer_key, 0) + 1
            return is_active, self.unread.get(peer_key, 0)

    # --- Quản lý kết nối TCP (Tầng TCP gọi) ---

    def register_connection(self, peer_key: PeerKey, sock: socket.socket) -> None:
        with self.lock:
            old = self.connections.get(peer_key)
            if old is not None and old is not sock:
                try:
                    old.close()
                except OSError:
                    pass
            self.connections[peer_key] = sock
            self.send_locks.setdefault(peer_key, threading.Lock())

    def get_connection(self, peer_key: PeerKey) -> Optional[socket.socket]:
        with self.lock:
            return self.connections.get(peer_key)

    def get_send_lock(self, peer_key: PeerKey) -> threading.Lock:
        with self.lock:
            return self.send_locks.setdefault(peer_key, threading.Lock())

    def remove_connection(self, peer_key: PeerKey, expected_sock: Optional[socket.socket] = None) -> bool:
        """Gỡ và đóng kết nối TCP. Trả về True nếu đã gỡ kết nối đang hoạt động."""
        with self.lock:
            sock = self.connections.get(peer_key)
            if sock is None:
                return False
            if expected_sock is not None and sock is not expected_sock:
                return False
            self.connections.pop(peer_key, None)
            try:
                sock.close()
            except OSError:
                pass
            return True

    def close_all(self) -> None:
        """Đóng toàn bộ socket và báo hiệu dừng các luồng nền."""
        self.running.clear()
        self.stop_event.set()
        with self.lock:
            for sock in self.connections.values():
                try:
                    sock.close()
                except OSError:
                    pass
            self.connections.clear()
