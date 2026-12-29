"""Test quản lý học liệu: học phần, tải lên, phiên bản, phân quyền."""

import hashlib
import io
import zipfile

import pytest
from sqlalchemy import select

from app.core.security import create_access_token
from app.modules.analytics.models import AccessLog
from app.modules.auth.models import ClassGroup, User
from app.modules.library.models import DocumentVersion, PageText
from app.modules.library.permissions import allowed_version_ids

PDF = b"%PDF-1.7\nnoi dung gia"


def office_file(member: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(member, "<xml/>")
    return buffer.getvalue()


class Api:
    """Gọi API dưới danh nghĩa một người dùng cho gọn."""

    def __init__(self, client, user):
        self.client = client
        self.headers = {"Authorization": f"Bearer {create_access_token(user.id, user.role, user.password_hash)}"}

    def __call__(self, method, path, **kwargs):
        return self.client.request(method, f"/api{path}", headers=self.headers, **kwargs)

    def upload(self, course_id, content=PDF, name="bai.pdf", **fields):
        data = {
            "course_id": course_id,
            "title": "Giáo trình Kỹ thuật",
            "author": "Tác giả X",
            "kind": "giao_trinh",
            "license_note": "Tài liệu công khai",
        } | fields
        return self("POST", "/documents", data=data, files={"file": (name, content)})

    def new_version(self, doc_id, content, name="bai.pdf"):
        return self("POST", f"/documents/{doc_id}/versions", files={"file": (name, content)})


@pytest.fixture
def api(client, users):
    return {role: Api(client, user) for role, user in users.items()}


@pytest.fixture
def course(api):
    body = {"code": "KTLT", "name": "Kỹ thuật lập trình", "chapters": [{"order": 1, "title": "Chương 1"}]}
    response = api["admin"]("POST", "/courses", json=body)
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def doc(api, course):
    response = api["lecturer"].upload(course["id"], chapter_id=course["chapters"][0]["id"])
    assert response.status_code == 201, response.text
    return response.json()


def grant(api, doc, *rules):
    response = api["lecturer"]("PUT", f"/documents/{doc['id']}/access", json=list(rules))
    assert response.status_code == 204, response.text


def visible_ids(api):
    return [d["id"] for d in api("GET", "/documents").json()]


def stored_files(tmp_path):
    return [p for p in tmp_path.rglob("*") if p.is_file()]


# ---------- Học phần ----------


def test_courses_need_login_and_only_admin_can_edit(client, api, course):
    assert client.get("/api/courses").status_code == 401
    assert api["student"]("GET", "/courses").json() == [course]
    body = {"code": "X", "name": "X"}
    assert api["lecturer"]("POST", "/courses", json=body).status_code == 403
    assert api["admin"]("POST", "/courses", json={"code": "KTLT", "name": "Trùng"}).status_code == 409


def test_update_course_syncs_chapters(api, course):
    old = course["chapters"][0]
    body = {
        "code": "KTLT",
        "name": "Tên mới",
        "chapters": [{"id": old["id"], "order": 2, "title": "Đổi tên"}, {"order": 1, "title": "Thêm"}],
    }
    updated = api["admin"]("PUT", f"/courses/{course['id']}", json=body).json()
    assert updated["name"] == "Tên mới"
    assert [c["title"] for c in updated["chapters"]] == ["Thêm", "Đổi tên"]
    assert updated["chapters"][1]["id"] == old["id"]


def test_course_or_chapter_in_use_cannot_be_deleted(api, course, doc):
    url = f"/courses/{course['id']}"
    empty = {"code": "KTLT", "name": "Đã đổi", "chapters": []}
    assert api["admin"]("PUT", url, json=empty).status_code == 409
    assert api["admin"]("DELETE", url).status_code == 409
    assert api["admin"]("GET", "/courses").json() == [course]  # không bị sửa dở dang
    api["lecturer"]("DELETE", f"/documents/{doc['id']}")
    assert api["admin"]("DELETE", url).status_code == 204
    assert api["admin"]("GET", "/courses").json() == []


# ---------- Tải lên ----------


def test_upload_creates_version_one(doc, course, tmp_path):
    assert doc["current_version"]["version_no"] == 1
    assert doc["current_version"]["file_type"] == "pdf"
    assert doc["current_version"]["status"] == "pending"
    assert doc["current_version"]["uploaded_at"].endswith("Z")
    assert doc["chapter_id"] == course["chapters"][0]["id"]
    assert doc["can_download"] and doc["can_manage"] and doc["access"] == []
    assert len(stored_files(tmp_path)) == 1


@pytest.mark.parametrize(
    ("name", "member"), [("a.DOCX", "word/document.xml"), ("a.pptx", "ppt/presentation.xml")]
)
def test_upload_office_files(api, course, name, member):
    assert api["lecturer"].upload(course["id"], office_file(member), name).status_code == 201


@pytest.mark.parametrize(
    ("name", "content", "expected"),
    [
        ("virus.exe", b"MZ", 415),
        ("khong-duoi", PDF, 415),
        ("gia.pdf", b"khong phai pdf", 415),
        ("gia.docx", PDF, 415),
        ("nham.docx", office_file("ppt/presentation.xml"), 415),
        ("to.pdf", PDF + b"0" * 1024 * 1024, 413),
    ],
)
def test_bad_files_are_rejected_and_leave_nothing(api, course, tmp_path, name, content, expected):
    response = api["lecturer"].upload(course["id"], content, name)
    assert response.status_code == expected
    assert isinstance(response.json()["detail"], str)
    assert stored_files(tmp_path) == [] and visible_ids(api["admin"]) == []


def test_file_name_cannot_escape_storage(api, course, tmp_path):
    assert api["lecturer"].upload(course["id"], name="../../../thoat.pdf").status_code == 201
    (stored,) = stored_files(tmp_path)
    assert "thoat" not in stored.name


def test_upload_validates_input(api, course):
    other = {"code": "CTDL", "name": "CTDL", "chapters": [{"order": 1, "title": "C1"}]}
    other_chapter = api["admin"]("POST", "/courses", json=other).json()["chapters"][0]["id"]
    lecturer = api["lecturer"]
    assert api["student"].upload(course["id"]).status_code == 403
    assert lecturer.upload(999).status_code == 404
    assert lecturer.upload(course["id"], chapter_id=other_chapter).status_code == 422
    assert lecturer.upload(course["id"], title="   ").status_code == 422
    assert lecturer.upload(course["id"], kind="linh_tinh").status_code == 422
    assert lecturer.upload(course["id"], chapter_id="").status_code == 201  # form để trống ô chương


# ---------- Phiên bản ----------


def test_new_version_and_download_each(api, doc):
    lecturer, url = api["lecturer"], f"/documents/{doc['id']}"
    updated = lecturer.new_version(doc["id"], PDF + b" v2").json()
    assert [v["version_no"] for v in updated["versions"]] == [2, 1]
    assert updated["current_version"]["version_no"] == 2

    latest = lecturer("GET", f"{url}/download")
    assert latest.content == PDF + b" v2"
    assert "attachment" in latest.headers["content-disposition"]
    assert lecturer("GET", f"{url}/download", params={"version_no": 1}).content == PDF
    assert lecturer("GET", f"{url}/download", params={"version_no": 9}).status_code == 404


def test_identical_version_is_refused(api, doc, tmp_path):
    assert api["lecturer"].new_version(doc["id"], PDF).status_code == 409
    assert len(stored_files(tmp_path)) == 1


# ---------- Phân quyền ----------


def test_new_document_is_private(api, doc):
    url = f"/documents/{doc['id']}"
    assert visible_ids(api["student"]) == []
    for path in (url, f"{url}/download"):
        assert api["student"]("GET", path).status_code == 404
    assert visible_ids(api["lecturer"]) == visible_ids(api["admin"]) == [doc["id"]]


def test_view_without_download(api, doc):
    grant(api, doc, {"role": "student", "can_view": True, "can_download": False})
    url = f"/documents/{doc['id']}"
    seen = api["student"]("GET", url).json()
    assert seen["can_download"] is False and seen["can_manage"] is False and seen["access"] is None
    assert api["student"]("GET", f"{url}/download").status_code == 403


def test_grant_by_class_then_revoke(api, db, doc, users):
    outsider = User(username="hv2", password_hash="x", full_name="Lớp khác", role="student")
    outsider.classes.append(ClassGroup(code="KTLT-02", name="Lớp 02"))
    db.add(outsider)
    db.commit()
    class_id = users["student"].classes[0].id
    grant(api, doc, {"class_id": class_id, "can_view": True, "can_download": True})
    assert api["student"]("GET", f"/documents/{doc['id']}/download").status_code == 200
    assert visible_ids(Api(api["student"].client, outsider)) == []
    grant(api, doc)
    assert visible_ids(api["student"]) == []


def test_only_owner_or_admin_can_manage(api, db, doc):
    other = User(username="gv2", password_hash="x", full_name="GV khác", role="lecturer")
    db.add(other)
    db.commit()
    grant(api, doc, {"role": "lecturer"}, {"role": "student"})
    url = f"/documents/{doc['id']}"
    for who in (Api(api["admin"].client, other), api["student"]):
        assert who("GET", url).status_code == 200
        assert who("PATCH", url, json={"title": "Sửa trộm"}).status_code == 403
        assert who("PUT", f"{url}/access", json=[]).status_code == 403
        assert who("DELETE", url).status_code == 403
        assert who.new_version(doc["id"], PDF + b"x").status_code == 403
    assert api["admin"]("PATCH", url, json={"title": "Admin sửa"}).json()["title"] == "Admin sửa"


@pytest.mark.parametrize(
    "rules",
    [
        [{"can_view": True}],
        [{"role": "student", "class_id": 1}],
        [{"role": "student"}, {"role": "student"}],
        [{"role": "student", "can_view": False, "can_download": True}],
        [{"class_id": 999}],
        [{"role": "hieu_truong"}],
    ],
)
def test_invalid_access_rules(api, doc, rules):
    grant(api, doc, {"role": "lecturer"})
    url = f"/documents/{doc['id']}"
    assert api["lecturer"]("PUT", f"{url}/access", json=rules).status_code == 422
    assert [r["role"] for r in api["lecturer"]("GET", url).json()["access"]] == ["lecturer"]


# ---------- Tìm, sửa, xoá ----------


def test_filter_documents(api, course, doc):
    other = api["lecturer"].upload(course["id"], title="Slide sắp xếp").json()

    def ids(**params):
        return {d["id"] for d in api["lecturer"]("GET", "/documents", params=params).json()}

    assert ids(q="ky thuat") == ids(q="KỸ THUẬT") == {doc["id"]}
    assert ids(chapter_id=doc["chapter_id"]) == {doc["id"]}
    assert ids(course_id=course["id"]) == {doc["id"], other["id"]}
    assert ids(course_id=999) == set()


def test_patch_document(api, course, doc):
    url = f"/documents/{doc['id']}"
    changed = api["lecturer"]("PATCH", url, json={"title": "Mới", "chapter_id": None}).json()
    assert changed["title"] == "Mới" and changed["chapter_id"] is None
    assert changed["author"] == doc["author"]
    assert api["lecturer"]("PATCH", url, json={"title": None}).status_code == 422


def test_moving_course_drops_old_chapter(api, doc):
    new = api["admin"]("POST", "/courses", json={"code": "CTDL", "name": "CTDL"}).json()
    moved = api["lecturer"]("PATCH", f"/documents/{doc['id']}", json={"course_id": new["id"]}).json()
    assert moved["course_id"] == new["id"] and moved["chapter_id"] is None


def test_delete_removes_everything_but_keeps_logs(api, db, doc, tmp_path):
    db.add(PageText(version_id=doc["current_version"]["id"], page_no=1, text="x"))
    db.commit()
    grant(api, doc, {"role": "student"})
    api["student"]("GET", f"/documents/{doc['id']}")
    assert api["lecturer"]("DELETE", f"/documents/{doc['id']}").status_code == 204
    assert stored_files(tmp_path) == []
    assert db.scalars(select(DocumentVersion)).all() == db.scalars(select(PageText)).all() == []
    logs = db.scalars(select(AccessLog)).all()
    assert [(log.action, log.document_id) for log in logs] == [("view", None)]


# ---------- Hàm cho search và rag ----------


def test_allowed_version_ids_uses_newest_ready_version(api, db, doc, users):
    def set_status(version_id, status):
        db.get(DocumentVersion, version_id).status = status
        db.commit()

    student, v1 = users["student"], doc["current_version"]["id"]
    set_status(v1, "ready")
    assert allowed_version_ids(db, student) == set()  # chưa được cấp quyền
    grant(api, doc, {"role": "student"})
    assert allowed_version_ids(db, student) == {v1}

    v2 = api["lecturer"].new_version(doc["id"], PDF + b"2").json()["current_version"]["id"]
    assert allowed_version_ids(db, student) == {v1}  # bản mới đang xử lý: vẫn dùng bản cũ
    set_status(v2, "failed")
    assert allowed_version_ids(db, student) == {v1}
    set_status(v2, "ready")
    assert allowed_version_ids(db, student) == {v2}


# ---------- Cảnh báo tệp trùng ----------


def same_file(api, content=PDF):
    return api("GET", f"/documents/same-file?sha256={hashlib.sha256(content).hexdigest()}")


def test_same_file_lists_only_visible_documents(client, db, api, course, doc, users):
    other = User(username="gv2", full_name="gv2", role="lecturer", password_hash=users["lecturer"].password_hash)
    db.add(other)
    db.commit()
    other = Api(client, other)
    expected = [{"id": doc["id"], "title": doc["title"]}]
    assert same_file(api["lecturer"]).json() == expected
    assert same_file(api["admin"]).json() == expected
    assert same_file(other).json() == []  # tài liệu riêng tư của người khác: không để lộ
    grant(api, doc, {"role": "lecturer", "can_view": True})
    assert same_file(other).json() == expected
    assert same_file(api["student"]).status_code == 403
    assert same_file(api["lecturer"], b"%PDF-khac").json() == []
    assert other.upload(course["id"]).status_code == 201  # chỉ cảnh báo, vẫn tải lên được


def test_same_file_looks_at_old_versions_once(api, doc):
    for content in (PDF + b"2", PDF):  # quay lại tệp của phiên bản 1
        assert api["lecturer"].new_version(doc["id"], content).status_code == 201
    assert [d["id"] for d in same_file(api["lecturer"]).json()] == [doc["id"]]
    assert [d["id"] for d in same_file(api["lecturer"], PDF + b"2").json()] == [doc["id"]]


@pytest.mark.parametrize("sha256", ["", "abc", "Z" * 64])
def test_same_file_rejects_bad_hash(api, sha256):
    assert api["lecturer"]("GET", f"/documents/same-file?sha256={sha256}").status_code == 422
