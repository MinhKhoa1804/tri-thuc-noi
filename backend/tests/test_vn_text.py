"""Test đặc tả cho vn_text (Hải). Các test này sẽ đỏ cho tới khi cài đặt xong."""

import unicodedata

from app.modules.ingest.vn_text import normalize, remove_accents, tokenize


def test_normalize_nfc_and_lowercase():
    decomposed = unicodedata.normalize("NFD", "Kỹ Thuật  Lập   Trình")
    assert normalize(decomposed) == "kỹ thuật lập trình"


def test_remove_accents():
    assert remove_accents("Đường đi ngắn nhất") == "Duong di ngan nhat"


def test_tokenize_compound_words():
    tokens = tokenize("Kỹ thuật lập trình, cấu trúc dữ liệu!")
    assert "lập_trình" in tokens
    assert "," not in tokens and "!" not in tokens
