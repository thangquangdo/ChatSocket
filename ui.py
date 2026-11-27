"""Tầng Giao diện Console (Main Thread) sử dụng prompt_toolkit.

Phụ trách: Thành viên 3 (nhánh `feat/console-ui`)
"""

from state import ChatState


def run_ui(state: ChatState) -> None:
    """Vòng lặp giao diện dòng lệnh chính.

    TODO (Thành viên 3):
    1. Dùng `PromptSession` và `with patch_stdout():` của `prompt_toolkit` để cố định dòng nhập `>` ở đáy màn hình.
    2. Hỗ trợ các lệnh bắt đầu bằng `/`:
       - `/list`: Gọi `state.get_online_peers()` và in danh sách người đang online.
       - `/chat <tên>`: Tìm peer bằng `state.find_peer_by_name(tên)`, gọi `state.set_current_chat(peer_key)` và in lịch sử chat.
       - `/send <đường_dẫn>`: Gọi `tcp_layer.send_file(...)` cho peer đang chat.
       - `/status <trạng_thái>`: Gọi `state.set_my_status(...)`.
       - `/help`: In hướng dẫn các lệnh.
       - `/quit`: Gọi `state.close_all()` và thoát vòng lặp.
    3. Nếu người dùng nhập văn bản thường (không bắt đầu bằng `/`):
       - Kiểm tra `state.get_current_chat()`, nếu đã chọn người chat thì gọi `tcp_layer.send_text_message(...)`.
    """
    raise NotImplementedError("TODO: Thành viên 3 cài đặt run_ui")
