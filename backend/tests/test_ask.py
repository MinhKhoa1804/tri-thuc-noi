"""Test quy trình trả lời, API hỏi đáp và nhật ký (LLM giả, không cần Ollama)."""

import json

import httpx
import pytest
from sqlalchemy.orm import sessionmaker

from app.contracts import Chunk, Citation, Page
from app.modules.analytics.models import AccessLog
from app.modules.rag import index, llm, pipeline, router
from app.modules.rag.models import QaLog
from app.modules.rag.pipeline import NOT_FOUND, build_prompt, fuse
from app.modules.search import service as search
from app.modules.search.bm25 import BM25Index
from tests.test_library import Api
from tests.test_search import library  # noqa: F401 (fixture)

TITLES = {1: "Giáo trình", 2: "Slide"}


def chunk(i, version_id=1, page_no=1):
    return Chunk(i, version_id, page_no, f"đoạn {i}")


# ---------- Trộn hạng ----------


def test_fuse_prefers_chunks_found_by_both():
    a, b, c = chunk(0, 1, 1), chunk(1, 1, 2), chunk(2, 1, 3)
    assert fuse([a, b, c], [(1, 3)], 2) == [c, a]  # 1/63 + 1/61 > 1/61
    assert fuse([a, b, c], [], 5) == [a, b, c]


def test_fuse_page_boosts_only_its_best_chunk():
    a, b, c = chunk(0, 1, 1), chunk(1, 1, 2), chunk(2, 1, 2)
    assert fuse([a, b, c], [(1, 2)], 3) == [b, a, c]


# ---------- Dẫn nguồn ----------


def fake_llm(monkeypatch, sources, text, supported=True):
    """LLM giả: trả bản nháp cho lời gọi trả lời, trả kết luận cho lời gọi kiểm tra."""

    def generate(_, user, fields):
        return {"co": supported} if "co" in fields else {"nguon": sources, "tra_loi": text}

    monkeypatch.setattr(llm, "generate", generate)


def test_sources_are_renumbered(monkeypatch):
    chunks = [chunk(0), chunk(1, 2, 7), chunk(2, 1, 9)]
    fake_llm(monkeypatch, [3, 1, 3, 9, 0], "Đoạn 2 [3]. Đoạn 0 [1, 3].")  # có số trùng và số bịa
    result = pipeline.answer("Hỏi?", chunks, TITLES)
    assert (result.text, result.found) == ("Đoạn 2. Đoạn 0. [1][2]", True)
    assert result.citations == [Citation(1, "Giáo trình", 9, "đoạn 2"), Citation(1, "Giáo trình", 1, "đoạn 0")]


def test_array_indexes_are_not_citations(monkeypatch):
    fake_llm(monkeypatch, [1], "Mảng a[i], a[1] và m[2][1].")
    assert pipeline.answer("Mảng a[i], a[1], m[2] là gì?", [chunk(0)], TITLES).text == "Mảng a[i], a[1] và m[2][1]. [1]"


def test_prompt_numbers_passages():
    prompt = build_prompt("Hỏi?", [chunk(0), chunk(1, 2, 7)], TITLES)
    assert "[1] (Giáo trình, trang 1)\nđoạn 0" in prompt and "[2] (Slide, trang 7)" in prompt
    assert "CÂU HỎI: Hỏi?" in prompt


@pytest.mark.parametrize(
    ("sources", "text", "supported"),
    [([], "", True), ([], "Trả lời không nguồn", True), ([7], "Nguồn bịa", True), ([1], "[1]", True), ([1], "Bịa thêm", True), ([1], "Đoạn 0", False)],
)
def test_refuses_without_real_source(monkeypatch, sources, text, supported):
    fake_llm(monkeypatch, sources, text, supported)
    result = pipeline.answer("Hỏi?", [chunk(0)], TITLES)
    assert (result.text, result.found, result.citations) == (NOT_FOUND, False, [])


def test_llm_is_asked_only_when_few_words_match(monkeypatch):
    page = Page(1, 1, "Đệ quy là khi một hàm tự gọi chính nó. Mỗi lần gọi tốn thêm bộ nhớ ngăn xếp.")
    keywords = BM25Index()
    keywords.add_pages([page], "Giáo trình")
    monkeypatch.setattr(search, "_index", keywords)
    chunks = [Chunk(0, 1, 1, page.text)]
    for verdict in (True, False):
        fake_llm(monkeypatch, [1], "", verdict)
        assert pipeline.supports("Đệ quy là gì?", chunks) and pipeline.supports("de quy la gi", chunks)
        assert pipeline.supports("Con trỏ thông minh là gì?", chunks) is verdict


def test_ungrounded_sentences_are_dropped():
    source = [Chunk(0, 1, 1, "Sắp xếp nhanh do C.A.R. Hoare phát triển năm 1960, dựa trên chia để trị.")]
    text = "Sắp xếp nhanh do C.A.R. Hoare phát triển. Nó chạy trên mọi máy tính hiện đại rất ổn định. Năm 1975."
    assert pipeline.keep_grounded(text, "Ai phát triển sắp xếp nhanh?", source) == (
        "Sắp xếp nhanh do C.A.R. Hoare phát triển."
    )
    # Câu trả lời chính sai năm thì bỏ hết, không giữ lại câu phụ
    assert pipeline.keep_grounded("Hoare phát triển năm 1975. Nó dựa trên chia để trị.", "", source) == ""


def test_grounding_accepts_list_numbers_and_small_digits():
    source = [Chunk(0, 1, 1, "Có ba cách cấp phát: tĩnh, tự động và động. Hàm calloc() xoá bộ nhớ về không.")]
    for text in ("Có ba cách cấp phát: 1. tĩnh, 2. tự động và 3. động.", "Hàm calloc() xoá bộ nhớ về 0."):
        assert pipeline.keep_grounded(text, "", source) == text


# ---------- Gọi Ollama ----------


@pytest.fixture
def ollama(monkeypatch):
    """Thay Ollama bằng hàm xử lý giả; trả về nơi đặt hàm và danh sách yêu cầu đã nhận."""
    state = {"requests": []}

    def handle(request):
        state["requests"].append(json.loads(request.content))
        return state["reply"](request)

    real = httpx.Client
    monkeypatch.setattr(llm.httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(handle), **kw))
    return state


def test_generate(ollama):
    ollama["reply"] = lambda _: httpx.Response(200, json={"message": {"content": '{"x": "Chào"}'}})
    assert llm.generate("luật", "hỏi", {"x": {"type": "string"}}) == {"x": "Chào"}
    sent = ollama["requests"][0]
    assert [m["role"] for m in sent["messages"]] == ["system", "user"] and sent["stream"] is False
    assert sent["format"]["required"] == ["x"]


def raise_(error):
    raise error


@pytest.mark.parametrize(
    ("reply", "message"),
    [
        (lambda _: httpx.Response(404, json={"error": "model not found"}), "ollama pull"),
        (lambda _: httpx.Response(500), "tạm thời"),
        (lambda _: httpx.Response(200, text="hỏng"), "tạm thời"),
        (lambda _: httpx.Response(200, json={"message": {"content": '{"x": "bị cắ'}}), "tạm thời"),
        (lambda r: raise_(httpx.ConnectError("x", request=r)), "tạm thời"),
        (lambda r: raise_(httpx.ReadTimeout("x", request=r)), "quá lâu"),
    ],
)
def test_generate_errors_are_readable(ollama, reply, message):
    ollama["reply"] = reply
    with pytest.raises(llm.LlmUnavailable, match=message):
        llm.generate("a", "b", {})


# ---------- API ----------


@pytest.fixture
def ask(client, db, users, library, monkeypatch):  # noqa: F811
    """Thư viện đã lập chỉ mục. LLM giả trích đoạn đầu tiên và lưu lại prompt nhận được."""
    sessions = sessionmaker(bind=db.get_bind())
    search.refresh(sessions)
    index.refresh(sessions)
    prompts = []

    def generate(_, user, fields):
        if "co" in fields:
            return {"co": True}
        prompts.append(user)
        return {"nguon": [1], "tra_loi": "Sắp xếp nhanh."}

    monkeypatch.setattr(llm, "generate", generate)
    monkeypatch.setattr(pipeline, "settings", pipeline.settings.__class__(rag_min_score=0.05))

    def call(role, question="sắp xếp nhanh", **body):
        return Api(client, users[role])("POST", "/ask", json={"question": question, **body})

    call.prompts = prompts
    call.as_ = lambda role: Api(client, users[role])
    return call


def test_ask_answers_with_source_and_logs(ask, db):
    body = ask("admin").json()
    assert body["found"] is True and body["text"] == "Sắp xếp nhanh. [1]"
    assert body["citations"][0].keys() == {"version_id", "document_title", "page_no", "quote"}
    log = db.query(QaLog).one()
    assert (log.found, log.citations) == (True, body["citations"])
    assert db.query(AccessLog).filter_by(action="ask").count() == 1


def test_student_never_reaches_private_documents(ask, db, library):  # noqa: F811
    body = ask("student").json()
    assert {c["version_id"] for c in body["citations"]} == {library[0].current_version_id}
    assert library[1].title not in ask.prompts[0]
    assert ask("student", course_id=library[1].course_id).json()["found"] is False
    assert len(ask.prompts) == 1  # không có tài liệu nào được xem thì không gọi LLM


def test_ask_validation(ask):
    assert ask("admin", " ").status_code == 422
    assert ask("admin", "x" * 501).status_code == 422
    assert ask("admin", course_id=999).status_code == 404


def test_llm_down_gives_503_and_frees_slot(ask, monkeypatch, db):
    monkeypatch.setattr(llm, "generate", lambda *_: raise_(llm.LlmUnavailable("Trợ lý nghỉ")))
    for _ in range(6):  # nhiều hơn số chỗ: chỗ phải được trả lại sau mỗi lỗi
        response = ask("admin")
        assert (response.status_code, response.json()["detail"]) == (503, "Trợ lý nghỉ")
    assert db.query(QaLog).count() == 0


def test_too_many_questions_at_once(ask, monkeypatch):
    monkeypatch.setattr(router, "_slots", router.threading.BoundedSemaphore(1))
    with router._slots:
        assert "nhiều người" in ask("admin").json()["detail"]
    assert ask("admin").status_code == 200


def test_review_logs(ask, users, db):
    ask("admin")
    ask("student", "zzz")  # không có thông tin
    admin = ask.as_("admin")
    page = admin("GET", "/qa-logs").json()
    assert page["total"] == 2 and page["items"][0]["user_full_name"] == "Test student"
    assert page["items"][0]["created_at"].endswith("Z")
    log_id = page["items"][1]["id"]
    body = {"flagged_wrong": True, "note": "Sai", "corrected_answer": "Đúng là..."}
    assert admin("PATCH", f"/qa-logs/{log_id}", json=body).json()["flag_note"] == "Sai"
    kept = admin("PATCH", f"/qa-logs/{log_id}", json={"flagged_wrong": True}).json()
    assert kept["corrected_answer"] == "Đúng là..."  # trường không gửi thì giữ nguyên
    assert db.get(QaLog, log_id).reviewed_by == users["admin"].id
    assert [i["id"] for i in admin("GET", "/qa-logs?flagged=true").json()["items"]] == [log_id]
    assert admin("GET", "/qa-logs?page=2").json() == {"items": [], "total": 2}
    assert admin("PATCH", "/qa-logs/999", json=body).status_code == 404
    assert ask.as_("student")("GET", "/qa-logs").status_code == 403


def test_lecturer_sees_only_logs_from_documents_they_can_view(ask, db, users, library):  # noqa: F811
    library[1].created_by = users["admin"].id
    db.commit()
    ask("admin", course_id=library[0].course_id)
    ask("admin", course_id=library[1].course_id)
    mine, hidden = db.query(QaLog).order_by(QaLog.id)
    lecturer = ask.as_("lecturer")
    page = lecturer("GET", "/qa-logs").json()
    assert (page["total"], [item["id"] for item in page["items"]]) == (1, [mine.id])
    assert lecturer("PATCH", f"/qa-logs/{hidden.id}", json={"flagged_wrong": True}).status_code == 404
    assert lecturer("PATCH", f"/qa-logs/{mine.id}", json={"flagged_wrong": True}).status_code == 200


def test_deleting_course_keeps_logs(ask, db):
    course = ask.as_("admin")("POST", "/courses", json={"code": "TAM", "name": "Tạm", "chapters": []}).json()
    ask("admin", course_id=course["id"])
    assert ask.as_("admin")("DELETE", f"/courses/{course['id']}").status_code == 204
    db.expire_all()
    assert db.query(QaLog).one().course_id is None
