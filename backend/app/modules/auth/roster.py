"""Đọc danh sách lớp từ Excel và ghi tệp tài khoản. Người trình bày: Khoa.

Giải thích: docs/giai_thich/auth.md. Phần này chỉ xử lý tệp, không đụng CSDL. Danh sách lớp thực tế
thường có vài dòng tiêu đề trường, lớp ở trên và dòng ký tên ở dưới, nên phải tự tìm dòng tên cột.
"""

from __future__ import annotations

import io
import re
import secrets
import zipfile
from dataclasses import dataclass

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font

from app.modules.ingest.vn_text import remove_accents

MAX_BYTES = 2 * 1024 * 1024
MAX_UNZIPPED = 50 * 1024 * 1024  # .xlsx là tệp nén: chặn tệp nhỏ nhưng bung ra rất lớn
MAX_STUDENTS = 300  # mỗi mật khẩu cố ý băm chậm, nhiều hơn thì yêu cầu chờ quá lâu
HEADER_WITHIN = 30  # dòng tên cột phải nằm trong chừng này dòng đầu
MAX_LINES = 5000  # Excel đôi khi lưu cả nghìn dòng trống ở cuối

USERNAME = re.compile(r"[A-Za-z0-9._-]{3,64}")

# Tên cột đã bỏ dấu, viết thường. Thứ tự là độ ưu tiên khi tệp có nhiều cột cùng khớp
_CODE_COLUMNS = (
    "ten dang nhap", "ma hoc vien", "ma sinh vien", "ma hv", "ma sv", "mshv", "mssv", "msv", "mhv", "username",
)  # fmt: skip
_NAME_COLUMNS = ("ho va ten", "ho ten", "ho ten hoc vien", "ho ten sinh vien", "ho va ten hoc vien", "full name")
_FAMILY_COLUMNS = ("ho dem", "ho va dem", "ho lot", "ho va ten dem", "ho va ten lot", "ho")
_GIVEN_COLUMNS = ("ten",)

# Bỏ những ký tự dễ nhìn nhầm: 0 O, 1 l I
_ALPHABET = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class RosterError(ValueError):
    """Tệp không dùng được. Nội dung lỗi hiện được cho người dùng."""


@dataclass(frozen=True)
class Student:
    line: int  # số dòng trong Excel, để người dùng tìm lại
    username: str
    full_name: str
    error: str = ""


def _text(cell) -> str:
    """Nội dung ô dạng chữ. Mã học viên gõ dạng số được Excel lưu là số thực: 20231234.0 -> "20231234"."""
    value = cell.value
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, int) and set(cell.number_format or "") == {"0"}:
        value = str(value).zfill(len(cell.number_format))  # ô định dạng "00000000" hiện cả số 0 ở đầu
    return " ".join(str(value).split())


def _column_name(text: str) -> str:
    """ "Họ và tên (*)" -> "ho va ten"."""
    return " ".join(re.findall(r"[a-z]+", remove_accents(text).lower()))


def _find_columns(names: list[str]) -> tuple[int, list[int]] | None:
    """Vị trí cột mã và (các) cột tên, nếu dòng này là dòng tên cột."""

    def first(candidates: tuple[str, ...]) -> int | None:
        return next((names.index(name) for name in candidates if name in names), None)

    code, name = first(_CODE_COLUMNS), first(_NAME_COLUMNS)
    if code is None:
        return None
    if name is not None:
        return code, [name]
    family, given = first(_FAMILY_COLUMNS), first(_GIVEN_COLUMNS)
    return (code, [family, given]) if family is not None and given is not None else None


def _check(username: str, full_name: str, seen: dict[str, int]) -> str:
    if not username:
        return "Thiếu mã học viên"
    if not full_name:
        return "Thiếu họ tên"
    if not USERNAME.fullmatch(username):
        return "Mã chỉ được gồm chữ không dấu, số, dấu chấm, gạch ngang, gạch dưới, từ 3 ký tự"
    if len(full_name) > 128:
        return "Họ tên quá dài"
    if username.lower() in seen:
        return f"Trùng mã với dòng {seen[username.lower()]}"
    return ""


def read(content: bytes) -> list[Student]:
    """Danh sách học viên trong tệp .xlsx; dòng có vấn đề vẫn trả về, kèm lý do. O(số ô đọc được)."""
    if len(content) > MAX_BYTES:
        raise RosterError("Tệp quá lớn, danh sách lớp tối đa 2 MB")
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            if sum(item.file_size for item in archive.infolist()) > MAX_UNZIPPED:
                raise RosterError("Tệp quá lớn sau khi giải nén")
        # data_only: ô chứa công thức thì lấy kết quả Excel đã tính sẵn
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except RosterError:
        raise
    except Exception as exc:  # tệp hỏng có thể làm openpyxl ném nhiều loại lỗi khác nhau
        raise RosterError("Không đọc được tệp. Hãy mở bằng Excel và lưu lại dạng .xlsx") from exc

    try:
        for sheet in workbook.worksheets:
            sheet.reset_dimensions()  # vài phần mềm ghi sai kích thước bảng, khiến chỉ đọc được một ô
            students = _read_sheet(sheet)
            if students is not None:
                break
        else:
            raise RosterError("Không tìm thấy dòng tên cột. Tệp cần có cột “Mã học viên” và cột “Họ tên”")
    except RosterError:
        raise
    except Exception as exc:
        raise RosterError("Không đọc được tệp. Hãy mở bằng Excel và lưu lại dạng .xlsx") from exc
    finally:
        workbook.close()
    if not students:
        raise RosterError("Danh sách không có học viên nào")
    if len(students) > MAX_STUDENTS:
        raise RosterError(f"Danh sách có hơn {MAX_STUDENTS} dòng, hãy chia thành nhiều tệp")
    return students


def _read_sheet(sheet) -> list[Student] | None:
    """None nếu trang tính này không có dòng tên cột."""
    columns = None
    students: list[Student] = []
    seen: dict[str, int] = {}
    for line, row in enumerate(sheet.iter_rows(max_row=MAX_LINES), start=1):
        cells = [_text(cell) for cell in row]
        if columns is None:
            if line > HEADER_WITHIN:
                return None
            columns = _find_columns([_column_name(cell) for cell in cells])
            continue
        code_column, name_columns = columns
        cells += [""] * (max(code_column, *name_columns) + 1 - len(cells))  # dòng ngắn hơn dòng tên cột
        username = cells[code_column]
        full_name = " ".join(filter(None, (cells[i] for i in name_columns)))
        if not username and not full_name:
            continue
        error = _check(username, full_name, seen)
        if not error:
            seen[username.lower()] = line
        students.append(Student(line, username, full_name, error))
        if len(students) > MAX_STUDENTS:
            break
    return students if columns else None


def new_password() -> str:
    """Mật khẩu ngẫu nhiên 10 ký tự (khoảng 58 bit), lấy từ nguồn ngẫu nhiên an toàn của hệ điều hành."""
    return "".join(secrets.choice(_ALPHABET) for _ in range(10))


def accounts_file(class_code: str, accounts: list[tuple[str, str, str]]) -> bytes:
    """Tệp Excel (tên đăng nhập, họ tên, mật khẩu ban đầu) để phát cho lớp."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Tài khoản"
    rows = [(f"Tài khoản lớp {class_code}",), ("Tên đăng nhập", "Họ tên", "Mật khẩu ban đầu"), *accounts]
    for line, row in enumerate(rows, start=1):
        for column, value in enumerate(row, start=1):
            cell = sheet.cell(line, column)
            cell.value = value
            cell.data_type = "s"  # luôn là chữ: họ tên bắt đầu bằng "=" không được thành công thức
            cell.font = Font(bold=line <= 2)
    for letter, width in {"A": 22, "B": 32, "C": 22}.items():
        sheet.column_dimensions[letter].width = width
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
