"""Test chia đoạn, kho vector và việc đồng bộ kho vector với CSDL (dùng mô hình nhúng giả)."""

import random

import numpy as np
import pytest
from sqlalchemy.orm import sessionmaker

from app.contracts import Chunk, Page
from app.modules.ingest import service as ingest
from app.modules.rag import index as rag
from app.modules.rag.chunking import MIN_CHUNK, chunk_pages, split_spans
from app.modules.rag.embedding import Embedder, EmbeddingUnavailable
from app.modules.rag.vector_store import VectorStore
from tests.test_ingest import version  # noqa: F401 (fixture)
from tests.test_search import add_version, library  # noqa: F401 (fixture)

# ---------- Chia đoạn ----------


def texts(text, size, overlap):
    return [c.text for c in chunk_pages([Page(1, 1, text)], size, overlap)]


def test_cuts_at_sentence_end_and_overlaps_whole_sentence():
    text = "Câu một dài vừa phải thôi nhé. Câu hai cũng dài như thế này. Câu ba kết thúc đoạn văn ở đây và dài hơn hẳn hai câu trước."
    assert texts(text, 95, 35) == [
        "Câu một dài vừa phải thôi nhé. Câu hai cũng dài như thế này.",
        "Câu hai cũng dài như thế này. Câu ba kết thúc đoạn văn ở đây và dài hơn hẳn hai câu trước.",
    ]


def test_does_not_cut_after_heading_number():
    text = "Nội dung mở đầu của trang này khá là ngắn gọn thôi. Chương 1. Tổng quan về kỹ thuật lập trình nâng cao."
    assert texts(text, 65, 0)[1].startswith("Chương 1. Tổng quan")


def test_short_tail_is_merged_not_dropped():
    text = "A" * 30 + " " + "b" * 60 + ". Hết."
    assert texts(text, 95, 0) == [text]


def test_blank_and_short_pages():
    pages = [Page(1, 1, ""), Page(1, 2, " \n "), Page(1, 3, "Ngắn")]
    assert [(c.page_no, c.text) for c in chunk_pages(pages, 100, 10)] == [(3, "Ngắn")]


def test_invalid_overlap():
    with pytest.raises(ValueError):
        chunk_pages([Page(1, 1, "x")], 100, 100)


def test_random_texts_keep_every_word():
    """Tính chất phải luôn đúng: phủ kín trang, không quá dài, luôn tiến lên, không cắt giữa từ."""
    rng = random.Random(5)
    for _ in range(500):
        words = ["từ" * rng.randint(1, 6) + rng.choice(["", "", "", ".", "?", ".\n", "\n", "1."]) for _ in range(rng.randint(1, 200))]
        text = " ".join(words)
        size = rng.choice([60, 150, 400])
        overlap = rng.choice([0, 20, size - 1])
        spans = split_spans(text, size, overlap)
        assert spans[0][0] == 0 and spans[-1][1] == len(text)
        for (start, end), (next_start, next_end) in zip(spans, spans[1:]):
            assert start < next_start <= end < next_end
            assert end - next_start <= overlap
        for start, end in spans:
            assert end - start <= size + MIN_CHUNK
            assert start == 0 or text[start - 1].isspace()
            assert end == len(text) or text[end - 1].isspace()


def test_text_without_any_space():
    spans = split_spans("x" * 1000, 300, 50)
    assert spans[0] == (0, 300) and spans[-1][1] == 1000


# ---------- Kho vector ----------


def chunk(i, version_id=1):
    return Chunk(i, version_id, 1, f"đoạn {i}")


def test_cosine_ignores_vector_length():
    store = VectorStore()
    store.add([chunk(0), chunk(1), chunk(2)], np.array([[10, 0], [1, 1], [-3, 0]]))
    result = [(c.chunk_id, round(score, 4)) for c, score in store.search(np.array([5, 0]), 3)]
    assert result == [(0, 1.0), (1, 0.7071), (2, -1.0)]


def test_search_equals_naive_formula():
    rng = np.random.default_rng(0)
    vectors = rng.normal(size=(300, 16))
    chunks = [chunk(i, version_id=i % 7) for i in range(300)]
    store = VectorStore()
    for v in range(7):
        rows = [i for i in range(300) if i % 7 == v]
        store.add([chunks[i] for i in rows], vectors[rows])
    for _ in range(20):
        q = rng.normal(size=16)
        naive = sorted(
            ((float(q @ x / np.linalg.norm(q) / np.linalg.norm(x)), c.chunk_id) for x, c in zip(vectors, chunks) if c.version_id in {2, 5}),
            reverse=True,
        )[:10]
        found = store.search(q, 10, {2, 5})
        assert [c.chunk_id for c, _ in found] == [i for _, i in naive]
        assert [s for _, s in found] == pytest.approx([s for s, _ in naive], abs=1e-5)


def test_edge_cases():
    store = VectorStore()
    assert store.search(np.ones(2), 5) == [] and store.next_id() == 0
    store.add([], np.zeros((0, 2)))
    store.add([chunk(4), chunk(5, 2)], np.array([[0, 0], [1, 0]]))
    assert store.next_id() == 6
    assert store.search(np.ones(2), 5, set()) == store.search(np.ones(2), 0) == []
    assert [c.chunk_id for c, _ in store.search(np.ones(2), 99, {2, 77})] == [5]
    with pytest.raises(ValueError):
        store.add([chunk(6)], np.ones((1, 3)))  # khác số chiều
    with pytest.raises(ValueError):
        store.add([chunk(6)], np.array([[np.nan, 1]]))
    with pytest.raises(ValueError):
        store.add([chunk(6)], np.ones((2, 2)))


def test_adding_a_version_again_replaces_it():
    store = VectorStore()
    store.add([chunk(0), chunk(1, 2)], np.eye(2))
    store.add([chunk(2)], np.array([[0, 1]]))
    assert len(store) == 2 and store.version_ids() == {1, 2}
    store.remove_version(1)
    store.remove_version(2)
    assert len(store) == 0
    store.add([chunk(0)], np.ones((1, 5)))  # kho rỗng thì nhận lại số chiều bất kỳ


def test_save_and_load(tmp_path):
    store = VectorStore("m|1|2")
    store.add([chunk(3), chunk(4, 2)], np.array([[3, 4], [1, 0]]))
    store.save(tmp_path)
    loaded = VectorStore.load(tmp_path)
    assert loaded.signature == "m|1|2" and loaded.next_id() == 5
    assert loaded.search(np.array([1, 0]), 2) == store.search(np.array([1, 0]), 2)
    assert [p.name for p in tmp_path.iterdir()] == ["vectors.npz"]
    (tmp_path / "vectors.npz").write_bytes(b"hong")
    with pytest.raises(ValueError):
        VectorStore.load(tmp_path)


# ---------- Mô hình nhúng ----------


def test_missing_model_is_explained(tmp_path):
    with pytest.raises(EmbeddingUnavailable, match="setup_embedding"):
        Embedder(str(tmp_path / "e5")).encode_query("a")


def test_e5_prefixes(monkeypatch):
    seen = []
    embedder = Embedder("models/multilingual-e5-small")
    monkeypatch.setattr(embedder, "_encode", lambda t: seen.extend(t) or t)
    embedder.encode(["đoạn"])
    embedder.encode_query("hỏi")
    assert seen == ["passage: đoạn", "query: hỏi"]


# ---------- Đồng bộ với CSDL ----------


def test_process_embeds_and_retrieves(db, version, vector_store):  # noqa: F811
    ingest.process_version(version.id, sessionmaker(bind=db.get_bind()))
    db.expire_all()
    assert version.status == "ready"
    best, score = rag.retrieve("phân hoạch mảng", 1, {version.id})[0]
    assert best.version_id == version.id and "phân hoạch" in best.text and score > 0
    assert rag.retrieve("phân hoạch mảng", 1, {999}) == []


def test_missing_model_does_not_block_upload(db, version, vector_store, monkeypatch, tmp_path):  # noqa: F811
    working = rag._embedder
    monkeypatch.setattr(rag, "_embedder", Embedder(str(tmp_path / "khong-co")))
    sessions = sessionmaker(bind=db.get_bind())
    ingest.process_version(version.id, sessions)
    db.expire_all()
    assert version.status == "ready" and len(vector_store) == 0
    monkeypatch.setattr(rag, "_embedder", working)
    rag.refresh(sessions)  # tải mô hình xong, khởi động lại thì được nhúng bù
    assert vector_store.version_ids() == {version.id}


def test_stopping_while_embedding_leaves_job_unfinished(db, version, vector_store, monkeypatch):  # noqa: F811
    stopping = []
    real = rag.chunk_pages
    monkeypatch.setattr(rag, "chunk_pages", lambda *a: stopping.append(1) or real(*a))
    ingest.process_version(version.id, sessionmaker(bind=db.get_bind()), lambda: bool(stopping))
    db.expire_all()
    assert version.status == "processing" and len(vector_store) == 0


def test_refresh_follows_versions(db, library, vector_store):  # noqa: F811
    sessions = sessionmaker(bind=db.get_bind())
    rag.refresh(sessions)
    old = library[0].current_version_id
    assert vector_store.version_ids() == {old, library[1].current_version_id}
    new = add_version(db, library[0], 2, "Bản hai có nội dung khác")
    rag.refresh(sessions)
    assert vector_store.version_ids() == {new.id, library[1].current_version_id}
    ids = [c.chunk_id for c in vector_store._data.chunks]
    assert len(ids) == len(set(ids))


def test_changing_settings_discards_old_vectors(db, library, monkeypatch):  # noqa: F811
    from dataclasses import replace

    rag.load()
    rag.refresh(sessionmaker(bind=db.get_bind()))
    rag.load()
    assert len(rag._store) == 2  # khởi động lại bình thường thì dùng tiếp
    monkeypatch.setattr(rag, "settings", replace(rag.settings, chunk_size=500))
    rag.load()
    assert len(rag._store) == 0
