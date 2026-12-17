"""Tầng Giao diện Console (Main Thread) sử dụng prompt_toolkit."""

import os
from datetime import datetime

from prompt_toolkit import PromptSession
from prompt_toolkit.patch_stdout import patch_stdout

import tcp_layer
from state import ChatState


def _print_help() -> None:
    print(
        "\n--- Danh sách lệnh ---\n"
        "  /list                 Xem danh sách người đang online (đánh số thứ tự)\n"
        "  /chat <tên|số>        Kết nối TCP & mở khung chat với một người\n"
        "  /send <đường_dẫn>     Gửi file cho người đang chat\n"
        "  /status <online|away> Đổi trạng thái của bạn\n"
        "  /leave                Thoát khung chat hiện tại (alias: /back)\n"
        "  /help                 Hiện hướng dẫn này\n"
        "  /quit                 Thoát chương trình\n"
    )


def _handle_list(state: ChatState) -> None:
    peers = state.get_online_peers()
    unread = state.get_unread_counts()
    if not peers:
        state.set_last_listed_peers([])
        print("\n[*] Chưa tìm thấy ai khác trong mạng LAN.")
        return
    ordered_keys = list(peers.keys())
    state.set_last_listed_peers(ordered_keys)
    print("\n--- Danh sách Online ---")
    for idx, (ip, port) in enumerate(ordered_keys, start=1):
        info = peers[(ip, port)]
        u = unread.get((ip, port), 0)
        unread_tag = f" ({u} chưa đọc)" if u > 0 else ""
        print(f"  {idx}. {info['name']} [{info['status']}] ({ip}:{port}){unread_tag}")
    print()


def _handle_chat(arg: str, state: ChatState) -> None:
    if not arg:
        print("[!] Cú pháp: /chat <tên|số>")
        return
    peer_key = state.find_peer_by_name(arg)
    if peer_key is None:
        print(f"[!] Không tìm thấy '{arg}' trong danh sách online. Dùng /list để kiểm tra.")
        return

    peer_name = state.get_peer_name(peer_key)
    try:
        tcp_layer.ensure_connection(peer_key, state)
    except OSError as exc:
        print(f"[!] Không thể kết nối TCP tới {peer_name} ({peer_key[0]}:{peer_key[1]}): {exc}")
        return

    history = state.set_current_chat(peer_key)
    print(f"\n[*] Đã kết nối tới {peer_name} ({peer_key[0]}:{peer_key[1]})")
    print(f"=== Đang chat với {peer_name} ({peer_key[0]}:{peer_key[1]}) ===")
    for msg in history[-20:]:
        ts = datetime.fromtimestamp(msg["time"]).strftime("%H:%M:%S")
        who = "Bạn" if msg["is_me"] else msg["sender"]
        print(f"[{ts}] {who}: {msg['text']}")
    if not history:
        print("(Chưa có tin nhắn nào)")


def run_ui(state: ChatState) -> None:
    """Vòng lặp giao diện dòng lệnh chính với prompt_toolkit."""
    session = PromptSession()
    my_name, my_port, _ = state.get_identity()
    print(f"=== ChatSocket P2P LAN Chat | Bạn là: {my_name} (TCP Port {my_port}) ===")
    print("Gõ /help để xem danh sách lệnh.\n")

    with patch_stdout(raw=True):
        while state.running.is_set():
            current = state.get_current_chat()
            prompt_text = f"[{state.get_peer_name(current)}] > " if current else "[LAN] > "
            try:
                raw_input = session.prompt(prompt_text)
            except (KeyboardInterrupt, EOFError):
                state.close_all()
                break

            line = raw_input.strip()
            if not line:
                continue

            if line.startswith("/"):
                parts = line.split(" ", 1)
                cmd = parts[0].lower()
                arg = parts[1].strip() if len(parts) > 1 else ""

                if cmd in ("/quit", "/exit"):
                    print("Đang thoát...")
                    state.close_all()
                    break
                elif cmd == "/help":
                    _print_help()
                elif cmd == "/list":
                    _handle_list(state)
                elif cmd == "/chat":
                    _handle_chat(arg, state)
                elif cmd in ("/leave", "/back"):
                    state.set_current_chat(None)
                    print("[*] Đã thoát khỏi khung chat hiện tại.")
                elif cmd == "/status":
                    status = arg.lower()
                    if status not in ("online", "away"):
                        print("[!] Cú pháp: /status <online|away>")
                    else:
                        state.set_my_status(status)
                        print(f"[*] Đã đổi trạng thái thành: {status}")
                elif cmd == "/send":
                    if current is None:
                        print("[!] Hãy chọn người chat bằng /chat <tên> trước khi gửi file.")
                    elif not arg or not os.path.isfile(arg):
                        print(f"[!] Không tìm thấy file: {arg}")
                    else:
                        tcp_layer.send_file(current, arg, state)
                        print(f"[*] Đang gửi file '{os.path.basename(arg)}' dưới nền...")
                else:
                    print(f"[!] Lệnh không hợp lệ: {cmd}. Gõ /help để xem hướng dẫn.")
            else:
                if current is None:
                    print("[!] Bạn chưa chọn người chat. Dùng /list rồi /chat <tên>.")
                    continue
                try:
                    tcp_layer.send_text_message(current, line, state)
                    state.add_message(current, my_name, line, is_me=True)
                    print(f"[Bạn -> {state.get_peer_name(current)}]: {line}")
                except OSError as exc:
                    print(f"[!] Không gửi được tin nhắn: {exc}")
