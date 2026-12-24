"""Đo chất lượng tìm kiếm và trợ lý trên bộ câu hỏi mẫu (chức năng N3 trong đặc tả).

Cách chạy (trong thư mục backend, máy chủ đang chạy và đã nạp học liệu bằng load_samples.py):
    .venv\\Scripts\\python.exe scripts\\evaluate.py search
    .venv\\Scripts\\python.exe scripts\\evaluate.py ask        (35-60 phút trên máy không có GPU)

- search: 30 truy vấn trong data/seed/truy_van.csv. Đo tỉ lệ có trang đúng trong 1, 3, 10 kết quả đầu và MRR.
- ask: 50 câu trong data/seed/cau_hoi.csv, 5 câu cuối học liệu không trả lời được. Đo tỉ lệ đúng nguồn,
  tỉ lệ có đủ từ khoá của đáp án, tỉ lệ từ chối đúng.

Từ khoá chỉ là cách chấm tự động gần đúng: người vẫn phải đọc lại từng câu trả lời trong tệp kết quả và
sửa cột `dung` (1 hoặc 0) nếu máy chấm sai, rồi chạy `evaluate.py report` để tính lại. Cột `may_cham` giữ
nguyên để đối chiếu.
Bị ngắt giữa chừng thì chạy lại, những câu đã có trong tệp kết quả sẽ được bỏ qua.
"""

from __future__ import annotations

import argparse
import csv
import statistics
import sys
import time
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.modules.ingest.vn_text import remove_accents  # noqa: E402

SEED = BACKEND_DIR / "data" / "seed"
QUESTIONS = SEED / "cau_hoi.csv"
RESULTS = SEED / "ket_qua_tro_ly.csv"
FIELDS = ["stt", "cau_hoi", "dap_an", "tra_loi", "nguon", "tim_thay", "may_cham", "dung", "dung_nguon", "giay", "ghi_chu"]


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def expected_pages(text: str) -> set[tuple[str, int]]:
    """ "SQL: 3,4 | Hàng đợi: 1" -> {("SQL", 3), ("SQL", 4), ("Hàng đợi", 1)}."""
    pages = set()
    for part in filter(None, (part.strip() for part in text.split("|"))):
        title, numbers = part.rsplit(":", 1)
        pages |= {(title.strip(), int(number)) for number in numbers.split(",")}
    return pages


def has_keywords(answer: str, keywords: str) -> bool:
    """Đủ mọi nhóm từ khoá (cách nhau bằng ;), mỗi nhóm chỉ cần một từ (cách nhau bằng |)."""

    def plain(text: str) -> str:
        return " ".join(remove_accents(text).lower().split())

    text = plain(answer)
    return all(any(plain(word) in text for word in group.split("|")) for group in keywords.split(";"))


def percent(part: int, total: int) -> str:
    return f"{part}/{total} ({100 * part / total:.0f}%)" if total else "0/0"


# ---------- Tìm kiếm ----------


def evaluate_search(client: httpx.Client) -> None:
    ranks: dict[str, list[int]] = {"co": [], "khong": []}  # hạng của trang đúng đầu tiên, 0 = không thấy
    times = []
    for row in read_csv(SEED / "truy_van.csv"):
        started = time.perf_counter()
        response = client.get("/search", params={"q": row["truy_van"], "k": 10})
        times.append(time.perf_counter() - started)
        response.raise_for_status()
        found = [(hit["document_title"], hit["page_no"]) for hit in response.json()]
        correct = expected_pages(row["trang_dung"])
        rank = next((place for place, page in enumerate(found, start=1) if page in correct), 0)
        ranks[row["co_dau"]].append(rank)
        if rank != 1:
            print(f"  hạng {rank or '>10'}: {row['truy_van']!r}; đứng đầu là {found[:1]}, cần {row['trang_dung']}")
    for name, group in {"Có dấu": ranks["co"], "Không dấu": ranks["khong"], "Tất cả": [*ranks["co"], *ranks["khong"]]}.items():
        top = " | ".join(f"top {k}: {percent(sum(0 < rank <= k for rank in group), len(group))}" for k in (1, 3, 10))
        mrr = statistics.mean(1 / rank if rank else 0 for rank in group)
        print(f"{name:<10} {top} | MRR {mrr:.3f}")
    print(f"Thời gian mỗi truy vấn, trung vị: {statistics.median(times) * 1000:.0f} ms")


# ---------- Trợ lý ----------


def evaluate_ask(client: httpx.Client, questions: Path, results: Path) -> None:
    done = {row["stt"] for row in read_csv(results)} if results.exists() else set()
    with results.open("a", encoding="utf-8-sig" if not done else "utf-8", newline="") as file:
        writer = csv.DictWriter(file, FIELDS)
        if not done:
            writer.writeheader()
        for row in read_csv(questions):
            if row["stt"] in done:
                continue
            started = time.perf_counter()
            response = client.post("/ask", json={"question": row["cau_hoi"]})
            seconds = time.perf_counter() - started
            response.raise_for_status()
            answer = response.json()
            cited = [(item["document_title"], item["page_no"]) for item in answer["citations"]]
            if row["trang_dung"]:
                correct = answer["found"] and has_keywords(answer["text"], row["tu_khoa"])
            else:
                correct = not answer["found"]  # câu ngoài học liệu: đúng là phải nói không có thông tin
            writer.writerow(
                {
                    "stt": row["stt"],
                    "cau_hoi": row["cau_hoi"],
                    "dap_an": row["dap_an"],
                    "tra_loi": answer["text"],
                    "nguon": " | ".join(f"{title}: {page}" for title, page in cited),
                    "tim_thay": int(answer["found"]),
                    "may_cham": int(correct),
                    "dung": int(correct),
                    "dung_nguon": int(bool(set(cited) & expected_pages(row["trang_dung"]))),
                    "giay": round(seconds, 1),
                    "ghi_chu": "",
                }
            )
            file.flush()  # ngắt giữa chừng không mất những câu đã hỏi
            print(f"{row['stt']:>2} {'đúng' if correct else 'SAI '} {seconds:5.1f}s  {row['cau_hoi']}", flush=True)
    report(questions, results)


def report(questions: Path, results: Path) -> None:
    rows = read_csv(results)
    outside = {row["stt"] for row in read_csv(questions) if not row["trang_dung"]}
    inside_rows = [row for row in rows if row["stt"] not in outside]
    outside_rows = [row for row in rows if row["stt"] in outside]

    def count(group: list[dict], field: str) -> str:
        return percent(sum(row[field] == "1" for row in group), len(group))

    print(f"Câu có trong học liệu: trả lời đúng {count(inside_rows, 'dung')}, đúng nguồn {count(inside_rows, 'dung_nguon')}")
    print(f"  trợ lý có trả lời (không từ chối): {count(inside_rows, 'tim_thay')}")
    print(f"Câu ngoài học liệu: từ chối đúng {count(outside_rows, 'dung')}")
    print(f"Tổng: đúng {count(rows, 'dung')}")
    print(f"Thời gian trả lời, trung vị: {statistics.median(float(row['giay']) for row in rows):.0f} giây")


def main() -> None:
    parser = argparse.ArgumentParser(description="Đo chất lượng tìm kiếm và trợ lý")
    parser.add_argument("what", choices=["search", "ask", "report"])
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--questions", type=Path, default=QUESTIONS)
    parser.add_argument("--results", type=Path, default=RESULTS)
    options = parser.parse_args()
    if options.what == "report":
        return report(options.questions, options.results)
    client = httpx.Client(base_url=f"{options.url.rstrip('/')}/api", timeout=600)
    # Học viên mẫu, để đo đúng những gì người học nhìn thấy
    login = client.post("/auth/login", json={"username": "hv01", "password": "Hv@123"})
    if login.status_code != 200:
        sys.exit("Không đăng nhập được hv01. Đã chạy scripts/seed.py chưa?")
    client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
    if options.what == "search":
        evaluate_search(client)
    else:
        evaluate_ask(client, options.questions, options.results)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
