"""Nạp bộ học liệu mẫu (data/seed/hoc_lieu) vào hệ thống qua API.

Cách chạy (trong thư mục backend, máy chủ đang chạy và đã có dữ liệu của seed.py):
    .venv\\Scripts\\python.exe scripts\\load_samples.py
    .venv\\Scripts\\python.exe scripts\\load_samples.py --url http://127.0.0.1:8011

Mỗi tài liệu do giảng viên mẫu của học phần đó tải lên, và mở cho mọi giảng viên, học viên xem và tải.
Chạy lại không tải trùng: tài liệu đã có cùng tên trong học phần thì bỏ qua.
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

import httpx

SAMPLES = Path(__file__).resolve().parents[1] / "data" / "seed" / "hoc_lieu"
LECTURERS = {"KTLT": "gv01", "CTDL": "gv02", "CSDL": "gv03"}
PASSWORD = "Gv@123"  # tài khoản giả lập, xem data/seed/README.md
OPEN_TO_ALL = [{"role": role, "can_view": True, "can_download": True} for role in ("lecturer", "student")]


def login(url: str, username: str, password: str) -> httpx.Client:
    """Đăng nhập và trả về client đã gắn token."""
    client = httpx.Client(base_url=f"{url}/api", timeout=120)
    response = client.post("/auth/login", json={"username": username, "password": password})
    if response.status_code != 200:
        sys.exit(f"Không đăng nhập được {username}. Đã chạy scripts/seed.py chưa?")
    client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
    return client


def upload(client: httpx.Client, row: dict, courses: dict) -> bool:
    """Tải một tài liệu lên và mở quyền xem. False nếu đã có sẵn."""
    course = courses[row["hoc_phan"]]
    existing = client.get("/documents", params={"course_id": course["id"]}).json()
    if any(item["title"] == row["ten_tai_lieu"] for item in existing):
        return False
    chapter = next(item for item in course["chapters"] if item["order"] == int(row["chuong"]))
    with (SAMPLES / row["tep"]).open("rb") as file:
        response = client.post(
            "/documents",
            data={
                "course_id": course["id"],
                "chapter_id": chapter["id"],
                "title": row["ten_tai_lieu"],
                "author": row["tac_gia"],
                "kind": row["loai"],
                "license_note": f"{row['giay_phep']}. Nguồn: {row['nguon']}",
            },
            files={"file": (row["tep"], file)},
        )
    response.raise_for_status()
    client.put(f"/documents/{response.json()['id']}/access", json=OPEN_TO_ALL).raise_for_status()
    return True


def wait_until_ready(client: httpx.Client) -> dict[str, str]:
    """Chờ máy chủ đọc chữ và lập chỉ mục xong, in tiến độ. Trả về trạng thái theo tên tài liệu."""
    while True:
        states = {item["title"]: item["current_version"]["status"] for item in client.get("/documents").json()}
        waiting = [title for title, state in states.items() if state in ("pending", "processing")]
        if not waiting:
            return states
        print(f"  còn {len(waiting)} tài liệu đang xử lý...", flush=True)
        time.sleep(10)


def main() -> None:
    parser = argparse.ArgumentParser(description="Nạp học liệu mẫu")
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    url = parser.parse_args().url.rstrip("/")
    with (SAMPLES / "danh_sach.csv").open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))

    clients = {code: login(url, username, PASSWORD) for code, username in LECTURERS.items()}
    courses = {course["code"]: course for course in clients["KTLT"].get("/courses").json()}
    for row in rows:
        added = upload(clients[row["hoc_phan"]], row, courses)
        print(("Đã tải lên: " if added else "Đã có sẵn: ") + row["ten_tai_lieu"], flush=True)

    states = wait_until_ready(clients["KTLT"])
    failed = [title for title, state in states.items() if state != "ready"]
    print(f"Xong. {len(states) - len(failed)} tài liệu sẵn sàng." + (f" Lỗi: {failed}" if failed else ""))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
