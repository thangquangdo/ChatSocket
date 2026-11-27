"""Điểm khởi chạy chính của ứng dụng P2P LAN Chat."""

import argparse
import threading

from protocol import DEFAULT_TCP_PORT
from state import ChatState
from tcp_layer import tcp_acceptor
from udp_layer import udp_broadcaster, udp_listener
from ui import run_ui


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="P2P LAN Chat (UDP Discovery + TCP Transfer)")
    parser.add_argument("--name", type=str, help="Tên hiển thị của bạn trong mạng LAN")
    parser.add_argument("--port", type=int, default=DEFAULT_TCP_PORT, help="Cổng TCP lắng nghe (mặc định: 5000)")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    name = args.name or input("Nhập tên của bạn: ").strip() or "Anonymous"
    tcp_port = args.port

    state = ChatState(my_name=name, my_tcp_port=tcp_port)

    threads = [
        threading.Thread(target=udp_broadcaster, args=(state,), name="UDP-Broadcaster", daemon=True),
        threading.Thread(target=udp_listener, args=(state,), name="UDP-Listener", daemon=True),
        threading.Thread(target=tcp_acceptor, args=(state,), name="TCP-Acceptor", daemon=True),
    ]

    for t in threads:
        t.start()

    try:
        run_ui(state)
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        state.close_all()


if __name__ == "__main__":
    main()
