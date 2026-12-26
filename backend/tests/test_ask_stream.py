"""Test trả lời hiện dần, lịch sử hội thoại và câu hỏi gợi ý (LLM giả, không cần Ollama)."""

import itertools
import json
import threading
from datetime import datetime, timedelta

import httpx
import pytest

from app.contracts import Chunk
from app.modules.analytics.models import AccessLog
from app.modules.library.models import DocumentAccess, PageText
from app.modules.rag import conversations, llm, pipeline, router, service, suggest
from app.modules.rag.models import Conversation, ConversationTurn, QaLog
from app.modules.study.models import StudyCard, StudySet
from tests.test_ask import TITLES, ask, chunk, ollama, raise_  # noqa: F401 (fixture)
from tests.test_search import library  # noqa: F401 (fixture)


def typed(sources, text):
    """Bản nháp hiện dần từng ký tự, giống thứ llm.stream trả về."""
    yield {"nguon": sources}
    for end in range(len(text) + 1):
        yield {"nguon": sources, "tra_loi": text[:end]}


# ---------- Đọc JSON viết dở ----------


def test_partial_json_at_every_position():
    raw = '{"nguon": [1, 2], "tra_loi": "Nói \\"là\\" \\u00e1\\nhết."}'
    full = json.loads(raw)
    seen = [part for end in range(len(raw) + 1) if (part := llm.parse_partial(raw[:end])) is not None]
    assert seen[-1] == full
    for part in seen:
        assert part.get("nguon", full["nguon"]) == full["nguon"]  # không bao giờ thấy danh sách nguồn thiếu
        assert full["tra_loi"].startswith(part.get("tra_loi", ""))


def reply_lines(*pieces):
    lines = [json.dumps({"message": {"content": piece}}) for piece in pieces]
    return lambda _: httpx.Response(200, text="\n".join(lines))


def test_stream_from_ollama(ollama):  # noqa: F811
    ollama["reply"] = reply_lines('{"x": "Ch', "ào", '"}', "")
    assert list(llm.stream("a", "b", {"x": {"type": "string"}})) == [{"x": "Ch"}, {"x": "Chào"}, {"x": "Chào"}, {"x": "Chào"}]
    assert ollama["requests"][0]["stream"] is True


@pytest.mark.parametrize(
    ("reply", "message"),
    [
        (lambda _: httpx.Response(404, json={"error": "x"}), "ollama pull"),
        (lambda _: httpx.Response(500), "tạm thời"),
        (reply_lines('{"x": "bị cắ'), "tạm thời"),
        (lambda _: httpx.Response(200, text='{"error": "hết bộ nhớ"}'), "tạm thời"),
        (lambda r: raise_(httpx.ReadTimeout("x", request=r)), "quá lâu"),
    ],
)
def test_stream_errors_are_readable(ollama, reply, message):  # noqa: F811
    ollama["reply"] = reply
    with pytest.raises(llm.LlmUnavailable, match=message):
        list(llm.stream("a", "b", {}))


# ---------- Chỉ hiện phần đã kiểm tra ----------


def run(monkeypatch, sources, text, *, trusted=True, supported=True, source="Mảng lưu các phần tử liền nhau. Chỉ số bắt đầu từ 0."):
    monkeypatch.setattr(llm, "stream", lambda *_: typed(sources, text))
    monkeypatch.setattr(llm, "generate", lambda *_: {"co": supported})
    monkeypatch.setattr(pipeline, "mentions", lambda *_: trusted)
    shown = []
    result = pipeline.answer("Mảng là gì?", [Chunk(0, 1, 1, source)], TITLES, shown.append)
    return shown, result


def test_sentences_appear_one_by_one(monkeypatch):
    shown, result = run(monkeypatch, [1], "Mảng lưu các phần tử liền nhau. [1] Chỉ số bắt đầu từ 0.")
    assert shown == ["Mảng lưu các phần tử liền nhau."]
    assert result.text == "Mảng lưu các phần tử liền nhau. Chỉ số bắt đầu từ 0. [1]"


def test_shown_text_is_always_kept_in_the_answer(monkeypatch):
    text = "Mảng lưu các phần tử liền nhau. Nó ra đời ở Paris rất lâu rồi. Các phần tử liền nhau. Chỉ số bắt đầu từ 0."
    shown, result = run(monkeypatch, [1], text)
    assert len(shown) == 2 and all(result.text.startswith(part) for part in shown)
    assert not any("Paris" in part for part in shown)


@pytest.mark.parametrize(
    "case",
    [
        {"sources": [1], "trusted": False, "supported": False},  # phải chờ LLM kiểm tra, rồi bị từ chối
        {"sources": [7]},  # nguồn bịa
        {"sources": []},
        {"sources": [1], "source": "Nội dung hoàn toàn khác."},  # câu đầu không có căn cứ
    ],
)
def test_nothing_is_shown_before_a_refusal(monkeypatch, case):
    shown, result = run(monkeypatch, text="Mảng lưu các phần tử liền nhau. Chỉ số bắt đầu từ 0.", **case)
    assert (shown, result.found) == ([], False)


# ---------- API hiện dần ----------


@pytest.fixture
def stream(ask, monkeypatch):  # noqa: F811
    monkeypatch.setattr(llm, "stream", lambda *_: typed([1], "Sắp xếp nhanh. Sắp xếp."))
    monkeypatch.setattr(pipeline, "mentions", lambda *_: True)

    def call(role, question="sắp xếp nhanh", **body):
        response = ask.as_(role)("POST", "/ask/stream", json={"question": question, **body})
        if response.status_code != 200:
            return response
        return [json.loads(line) for line in response.text.splitlines()]

    call.as_ = ask.as_
    return call


def test_stream_events_and_history(stream, db):
    events = stream("student")
    assert [e["type"] for e in events] == ["reading", "text", "done"]
    assert events[0]["pages"][0].keys() == {"document_title", "page_no"}
    done = events[-1]
    assert done["answer"]["text"].startswith(events[1]["text"]) and done["answer"]["found"] is True
    assert db.query(AccessLog).filter_by(action="ask").count() == 1

    again = stream("student", "sắp xếp", conversation_id=done["conversation_id"])[-1]
    assert again["conversation_id"] == done["conversation_id"]
    mine = stream.as_("student")
    assert [c["title"] for c in mine("GET", "/conversations").json()] == ["sắp xếp nhanh"]
    detail = mine("GET", f"/conversations/{done['conversation_id']}").json()
    assert [t["question"] for t in detail["turns"]] == ["sắp xếp nhanh", "sắp xếp"]
    assert detail["turns"][0]["answer"] == done["answer"]["text"]
    assert detail["turns"][0]["citations"] == done["answer"]["citations"]


def test_newest_conversation_first(stream, monkeypatch):
    # Đồng hồ Windows có lúc chỉ nhảy mỗi 15 ms, hai lần hỏi liền nhau trong test có thể trùng giờ
    ticks = (datetime(2026, 1, 1) + timedelta(seconds=n) for n in itertools.count())
    monkeypatch.setattr(conversations, "utc_now", lambda: next(ticks))
    first, second = (stream("student", q)[-1]["conversation_id"] for q in ("sắp xếp nhanh", "x" * 200))
    listed = stream.as_("student")("GET", "/conversations").json()
    assert [c["id"] for c in listed] == [second, first] and len(listed[0]["title"]) == 80
    stream("student", conversation_id=first)
    assert stream.as_("student")("GET", "/conversations").json()[0]["id"] == first


def test_conversations_are_private(stream):
    number = stream("student")[-1]["conversation_id"]
    for role in ("admin", "lecturer"):
        other = stream.as_(role)
        assert other("GET", "/conversations").json() == []
        assert other("GET", f"/conversations/{number}").status_code == 404
        assert other("DELETE", f"/conversations/{number}").status_code == 404
        assert stream(role, conversation_id=number).status_code == 404


def test_answer_is_hidden_after_access_is_revoked(stream, db):
    number = stream("student")[-1]["conversation_id"]
    db.query(DocumentAccess).delete()
    db.commit()
    turn = stream.as_("student")("GET", f"/conversations/{number}").json()["turns"][0]
    assert (turn["question"], turn["answer"], turn["citations"]) == ("sắp xếp nhanh", None, [])


def test_deleting_conversation_keeps_log_for_lecturers(stream, db):
    number = stream("student")[-1]["conversation_id"]
    assert stream.as_("student")("DELETE", f"/conversations/{number}").status_code == 204
    assert (db.query(Conversation).count(), db.query(ConversationTurn).count(), db.query(QaLog).count()) == (0, 0, 1)
    assert stream("student")[-1]["conversation_id"] != number  # id đã xoá không được dùng lại


def test_conversation_deleted_while_answering(stream, db, monkeypatch):
    number = stream("student")[-1]["conversation_id"]

    def delete_then_write(*_):
        db.query(Conversation).delete()
        db.commit()
        yield from typed([1], "Sắp xếp nhanh.")

    monkeypatch.setattr(llm, "stream", delete_then_write)
    done = stream("student", conversation_id=number)[-1]
    assert (done["type"], done["conversation_id"], db.query(Conversation).count()) == ("done", None, 0)
    assert db.query(QaLog).count() == 2


def test_errors_end_the_stream_and_free_the_slot(stream, db, monkeypatch):
    for error, detail in ((llm.LlmUnavailable("Trợ lý nghỉ"), "Trợ lý nghỉ"), (ZeroDivisionError("bí mật"), "gặp lỗi")):
        monkeypatch.setattr(llm, "stream", lambda *_, error=error: raise_(error))
        for _ in range(6):
            last = stream("admin")[-1]
            assert last["type"] == "error" and detail in last["detail"] and "bí mật" not in last["detail"]
    assert (db.query(QaLog).count(), db.query(Conversation).count()) == (0, 0)


def test_stream_validation(stream, monkeypatch):
    assert stream("admin", " ").status_code == 422
    assert stream("admin", course_id=999).status_code == 404
    assert stream("admin", conversation_id=999).status_code == 404
    monkeypatch.setattr(router, "_slots", threading.BoundedSemaphore(1))
    with router._slots:
        assert "nhiều người" in stream("admin").json()["detail"]
    assert stream("admin")[-1]["type"] == "done"


def test_answer_is_saved_even_if_nobody_reads_the_stream(stream, db, users):
    """Người hỏi đóng trang: không ai đọc luồng nữa nhưng lượt hỏi vẫn vào lịch sử."""
    response = router.ask_stream(db, users["admin"], router.AskStreamIn(question="sắp xếp nhanh"))
    assert response.media_type == "application/x-ndjson"
    for thread in threading.enumerate():
        if thread.name == "ask":
            thread.join(10)
    assert (db.query(Conversation).count(), db.query(ConversationTurn).count()) == (1, 1)


def test_one_pending_question_per_user(stream, db, users, monkeypatch):
    """Người bỏ trang giữa chừng không chiếm được chỗ thứ hai; người khác vẫn hỏi được."""
    writing, go_on = threading.Event(), threading.Event()

    def slow(*_):
        writing.set()
        assert go_on.wait(10)
        yield from typed([1], "Sắp xếp nhanh.")

    monkeypatch.setattr(llm, "stream", slow)
    router.ask_stream(db, users["student"], router.AskStreamIn(question="sắp xếp nhanh"))  # hỏi rồi bỏ đi
    try:
        assert writing.wait(10)
        for path in ("/ask/stream", "/ask"):
            refused = stream.as_("student")("POST", path, json={"question": "sắp xếp"})
            assert refused.status_code == 409 and "Câu hỏi trước" in refused.json()["detail"]
        monkeypatch.setattr(llm, "stream", lambda *_: typed([1], "Sắp xếp nhanh."))
        assert stream("admin")[-1]["type"] == "done"
    finally:
        go_on.set()
    for thread in threading.enumerate():
        if thread.name == "ask":
            thread.join(10)
    assert stream("student")[-1]["type"] == "done"
    assert router._asking == set()


def test_place_is_free_before_done_is_sent(stream, monkeypatch):
    """Vừa nhận "done" là hỏi tiếp được, không bị báo câu trước vẫn đang trả lời."""
    seen = []

    class Watched(router.SimpleQueue):
        def put(self, event):
            if event and event["type"] == "done":
                seen.append(set(router._asking))
            super().put(event)

    monkeypatch.setattr(router, "SimpleQueue", Watched)
    assert stream("student")[-1]["type"] == "done"
    assert seen == [set()]


# ---------- Gợi ý ----------


@pytest.mark.parametrize(
    ("text", "term", "expected"),
    [
        ("Hàng đợi (queue) là một cấu trúc dữ liệu.", "Hàng đợi", True),
        ("C là một ngôn ngữ.", "C (ngôn ngữ lập trình)", True),
        ("Bài này nói về hàng đợi. Đây là phần đầu.", "Hàng đợi", False),
        ("Các loại sắp xếp.", "Sắp xếp", False),
        ("ABC là chữ cái.", "C", False),
        ("Gì đó là gì.", "()", False),
    ],
)
def test_defines(text, term, expected):
    assert suggest.defines(text, term) is expected


def test_suggestions_follow_permissions(stream, db, library):  # noqa: F811
    for document in library[:2]:
        page = db.query(PageText).filter_by(version_id=document.current_version_id, page_no=1).one()
        page.text = f"{document.title} là một khái niệm."
    study_set = StudySet(
        version_id=library[1].current_version_id, title="Bộ", page_from=1, page_to=1, target=4,
        status="ready", published=True, created_by=library[1].created_by,
    )  # fmt: skip
    db.add(study_set)
    db.flush()
    db.add(StudyCard(set_id=study_set.id, page_no=1, term="Thẻ riêng", description="x"))
    db.commit()
    url = "/ask/suggestions"
    assert stream.as_("student")("GET", url).json() == [f"{library[0].title} là gì?"]
    everything = stream.as_("admin")("GET", url).json()
    assert {"Thẻ riêng là gì?", f"{library[1].title} là gì?"} <= set(everything) and len(everything) <= suggest.LIMIT
    only = stream.as_("admin")("GET", f"{url}?course_id={library[0].course_id}").json()
    assert "Thẻ riêng là gì?" not in only
