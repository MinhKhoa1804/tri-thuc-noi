"""Test nhập danh sách lớp từ Excel."""

import base64
import io

import pytest
from openpyxl import Workbook, load_workbook
from sqlalchemy import select

from app.modules.auth import roster
from app.modules.auth.models import User
from app.modules.auth.roster import RosterError, Student
from tests.test_library import Api

HEADER = ["STT", "Mã học viên", "Họ và tên"]


def xlsx(*rows, before=()):
    """Tệp Excel có các dòng cho trước; `before` là số dòng của một trang tính đứng trước."""
    workbook = Workbook()
    sheet = workbook.active
    if before:
        for row in before:
            sheet.append(row)
        sheet = workbook.create_sheet()
    for row in rows:
        sheet.append(row)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


# ---------- Đọc tệp ----------


def test_read_skips_titles_blank_lines_and_other_sheets():
    content = xlsx(
        ["HỌC VIỆN X"], ["DANH SÁCH LỚP KTLT-01"], [], HEADER,
        [1, "HV001", "  Nguyễn   Văn A "], [], [2, "HV002", "Trần B"],
        before=[["Hướng dẫn"], ["Không phải danh sách"]],
    )  # fmt: skip
    assert roster.read(content) == [Student(5, "HV001", "Nguyễn Văn A"), Student(7, "HV002", "Trần B")]


@pytest.mark.parametrize(
    ("header", "row"),
    [
        (["MSSV", "Họ đệm", "Tên"], ["HV001", "Nguyễn Văn", "A"]),
        (["Tên", "Họ lót", "Mã SV"], ["A", "Nguyễn Văn", "HV001"]),
        (["HỌ TÊN (*)", "Ngày sinh", "Tên đăng nhập:"], ["Nguyễn Văn A", "01/01/2005", "HV001"]),
    ],
)
def test_read_understands_common_column_names(header, row):
    assert roster.read(xlsx(header, row)) == [Student(2, "HV001", "Nguyễn Văn A")]


def test_numeric_codes_keep_their_shape():
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Mã SV", "Họ tên"])
    sheet.append([20231234.0, "A B"])
    sheet.append([1234, "C D"])
    sheet["A3"].number_format = "00000000"
    buffer = io.BytesIO()
    workbook.save(buffer)
    assert [student.username for student in roster.read(buffer.getvalue())] == ["20231234", "00001234"]


def test_bad_lines_are_kept_with_a_reason():
    rows = [["HV001", "A"], ["hv001", "B"], ["", "C"], ["HV004", ""], ["mã sai", "D"], ["HV006", "Đ" * 129]]
    errors = [student.error for student in roster.read(xlsx(["Mã HV", "Họ tên"], *rows))]
    assert errors[0] == "" and all(errors[1:])
    assert "dòng 2" in errors[1]


def test_unusable_files_are_explained(monkeypatch):
    for content, message in [
        (b"khong phai excel", "Không đọc được"),
        (xlsx(["Họ tên", "Ngày sinh"], ["A", "B"]), "Mã học viên"),
        (xlsx(HEADER), "không có học viên"),
        (xlsx(HEADER, *([n, f"HV{n:03}", "A"] for n in range(roster.MAX_STUDENTS + 1))), "chia thành nhiều tệp"),
    ]:
        with pytest.raises(RosterError, match=message):
            roster.read(content)
    monkeypatch.setattr(roster, "MAX_UNZIPPED", 100)
    with pytest.raises(RosterError, match="giải nén"):
        roster.read(xlsx(HEADER, [1, "HV001", "A"]))


def test_accounts_file_never_contains_formulas():
    content = roster.accounts_file("KTLT-01", [("HV001", '=HYPERLINK("http://x")', "matkhau")])
    cell = load_workbook(io.BytesIO(content)).active["B3"]
    assert cell.data_type == "s" and cell.value.startswith("=HYPERLINK")


def test_passwords_are_random_and_readable():
    passwords = {roster.new_password() for _ in range(200)}
    assert len(passwords) == 200 and all(len(p) == 10 and not set(p) & set("0O1lI") for p in passwords)


# ---------- API ----------


@pytest.fixture
def api(client, users):
    return {role: Api(client, user) for role, user in users.items()}


def send(api, class_id, content, confirm=False):
    return api(
        "POST", f"/admin/classes/{class_id}/import", files={"file": ("lop.xlsx", content)}, data={"confirm": confirm}
    )


def test_preview_then_import_then_login(api, client, db, users):
    group = users["student"].classes[0]
    db.add(User(username="hv002", password_hash="x", full_name="Trần Bình", role="student"))
    db.commit()
    content = xlsx(
        HEADER,
        [1, "HV001", "Nguyễn A"], [2, "HV002", "Trần B"], [3, "student", "Test student"], [4, "lecturer", "Cô C"],
        [5, "", "Người lập bảng"],
    )  # fmt: skip
    before = len(db.scalars(select(User)).all())

    preview = send(api["admin"], group.id, content).json()
    assert [row["status"] for row in preview["rows"]] == ["new", "add", "member", "error", "error"]
    assert "Trần Bình" in preview["rows"][1]["note"] and preview["rows"][2]["note"] == ""
    assert preview["done"] is False and preview["accounts_file"] is None
    assert len(db.scalars(select(User)).all()) == before  # xem trước không ghi gì

    done = send(api["admin"], group.id, content, confirm=True).json()
    assert done["done"] is True
    db.expire_all()
    assert {user.username for user in group.members} == {"HV001", "hv002", "student"}
    assert db.scalar(select(User).where(User.username == "hv002")).full_name == "Trần Bình"

    sheet = load_workbook(io.BytesIO(base64.b64decode(done["accounts_file"]))).active
    accounts = list(sheet.iter_rows(min_row=3, values_only=True))
    assert [row[:2] for row in accounts] == [("HV001", "Nguyễn A")]  # chỉ tài khoản mới
    login = client.post("/api/auth/login", json={"username": "HV001", "password": accounts[0][2]})
    assert login.status_code == 200

    # Nhập lại cùng tệp thì không đổi gì
    again = send(api["admin"], group.id, content, confirm=True).json()
    assert [row["status"] for row in again["rows"]] == ["member", "member", "member", "error", "error"]
    assert again["accounts_file"] is None


def test_import_is_admin_only_and_validated(api, users):
    class_id = users["student"].classes[0].id
    content = xlsx(HEADER, [1, "HV001", "A"])
    assert send(api["lecturer"], class_id, content).status_code == 403
    assert send(api["admin"], 999, content).status_code == 404
    bad = send(api["admin"], class_id, b"x")
    assert bad.status_code == 422 and ".xlsx" in bad.json()["detail"]
    assert send(api["admin"], class_id, b"x" * (roster.MAX_BYTES + 1)).status_code == 422
