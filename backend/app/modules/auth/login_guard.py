"""Chặn dò mật khẩu: một tài khoản chỉ được thử một số lần trong một khoảng thời gian.

Cấu trúc dữ liệu: bảng băm `tài khoản -> hàng đợi các lần thử`. Mỗi lần thử bỏ các mốc đã quá hạn ở đầu
hàng đợi (cửa sổ trượt), nên trung bình tốn O(1).

Đếm theo tên đăng nhập chứ không theo địa chỉ máy, vì cả lớp chung một Wi-Fi thường có chung địa chỉ.
Đổi lại, người lạ có thể cố tình gõ sai để một tài khoản tạm thời không đăng nhập được; ai đang đăng nhập
thì không bị ảnh hưởng.

Đổi mật khẩu và chuyển quyền tối cao cũng hỏi mật khẩu, nên có bộ đếm riêng (`password_guard`), tính theo mã
người dùng. Tách khỏi bộ đếm đăng nhập để người lạ gõ sai ở trang đăng nhập không khoá được hai chức năng này.

Số đếm nằm trong bộ nhớ, khởi động lại máy chủ là đếm lại từ đầu.
"""

from __future__ import annotations

import math
import time
from collections import deque
from collections.abc import Callable
from threading import Lock

MAX_ATTEMPTS = 10
WINDOW_SECONDS = 15 * 60
MAX_NAMES = 10_000  # quá số này thì dọn các tên đã hết hạn, để gửi tên ngẫu nhiên không làm đầy bộ nhớ


class LoginGuard:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._attempts: dict[str, deque[float]] = {}
        self._lock = Lock()  # FastAPI chạy các yêu cầu đăng nhập ở nhiều luồng

    def try_enter(self, username: str) -> int:
        """Ghi nhận một lần thử. Trả 0 nếu được phép, ngược lại là số giây phải chờ.

        Ghi trước khi kiểm tra mật khẩu, để gửi nhiều yêu cầu cùng lúc cũng không vượt được giới hạn.
        """
        now = self._clock()
        with self._lock:
            if len(self._attempts) >= MAX_NAMES and username not in self._attempts:
                self._attempts = {n: t for n, t in self._attempts.items() if t[-1] > now - WINDOW_SECONDS}
            times = self._attempts.setdefault(username, deque())
            while times and times[0] <= now - WINDOW_SECONDS:
                times.popleft()
            if len(times) >= MAX_ATTEMPTS:
                return math.ceil(times[0] + WINDOW_SECONDS - now)
            times.append(now)
            return 0

    def succeeded(self, username: str) -> None:
        """Đăng nhập đúng thì xoá các lần gõ sai trước đó."""
        with self._lock:
            self._attempts.pop(username, None)


guard = LoginGuard()  # trang đăng nhập
password_guard = LoginGuard()  # người đang đăng nhập nhập lại mật khẩu của mình
