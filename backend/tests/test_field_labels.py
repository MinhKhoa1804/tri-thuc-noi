"""Báo lỗi nhập liệu bằng tên ô tiếng Việt."""

from app.core.errors import FIELD_LABELS
from app.main import app
from tests.test_library import Api

PREFIX = "Dữ liệu gửi lên thiếu hoặc không hợp lệ"


def _input_names(node, spec, seen=()):
    """Mọi tên ô trong một mô tả dữ liệu, kể cả ô nằm trong danh sách con."""
    if "$ref" in node:
        name = node["$ref"].split("/")[-1]
        return set() if name in seen else _input_names(spec["components"]["schemas"][name], spec, (*seen, name))
    names = set(node.get("properties", {}))
    children = [*node.get("properties", {}).values(), *node.get("anyOf", []), *node.get("allOf", [])]
    if "items" in node:
        children.append(node["items"])
    return names.union(*(_input_names(child, spec, seen) for child in children))


def test_every_input_has_a_vietnamese_name():
    spec, names = app.openapi(), set()
    for operations in spec["paths"].values():
        for operation in operations.values():
            names |= {p["name"] for p in operation.get("parameters", [])}
            for content in operation.get("requestBody", {}).get("content", {}).values():
                names |= _input_names(content["schema"], spec)
    assert {"license_note", "chapters", "order", "due_at"} <= names  # cách lấy tên vẫn còn đúng
    assert names - FIELD_LABELS.keys() == set()


def test_messages_name_the_fields(client, users):
    lecturer, admin = Api(client, users["lecturer"]), Api(client, users["admin"])
    form = lecturer("POST", "/documents", data={"course_id": 1, "title": "A"}, files={"file": ("a.pdf", b"x")})
    assert form.status_code == 422
    assert form.json()["detail"] == f"{PREFIX}: Tác giả, Loại tài liệu, Căn cứ được phép sử dụng"

    course = {"code": "A", "name": "A", "chapters": [{"order": 1, "title": "x"}, {"order": 2, "title": ""}]}
    assert admin("POST", "/courses", json=course).json()["detail"] == f"{PREFIX}: Chương 2 – Tiêu đề"


def test_broken_json_does_not_show_a_position(client):
    response = client.post("/api/auth/login", content="{hỏng", headers={"Content-Type": "application/json"})
    assert response.status_code == 422
    assert response.json()["detail"] == PREFIX
