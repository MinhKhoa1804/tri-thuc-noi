"""Test cho vn_text."""

import unicodedata

from app.modules.ingest.vn_text import fix_unicode, normalize, remove_accents, syllables, tokenize


def test_normalize_nfc_and_lowercase():
    decomposed = unicodedata.normalize("NFD", "Kỹ Thuật  Lập   Trình")
    assert normalize(decomposed) == "kỹ thuật lập trình"


def test_normalize_tone_position_old_to_new():
    assert normalize("Hòa bình, sức khỏe, thủy lợi") == "hoà bình, sức khoẻ, thuỷ lợi"
    # Kiểu mới giữ nguyên
    assert normalize("hoà khoẻ thuỷ") == "hoà khoẻ thuỷ"


def test_tone_position_does_not_touch_other_words():
    # Dấu đã nằm trên nguyên âm thứ hai, hoặc không phải cặp oa/oe/uy
    for word in ["hoàng", "toán", "quyết", "xoắn", "hoặc", "quý", "đồ", "thuở"]:
        assert normalize(word) == word


def test_fix_unicode_keeps_case_and_spaces():
    assert fix_unicode("Thủy  Lợi") == "Thuỷ  Lợi"


def test_remove_accents():
    assert remove_accents("Đường đi ngắn nhất") == "Duong di ngan nhat"
    assert remove_accents("Kỹ thuật LẬP TRÌNH") == "Ky thuat LAP TRINH"


def test_remove_accents_works_on_decomposed_input():
    assert remove_accents(unicodedata.normalize("NFD", "ệ")) == "e"


def test_tokenize_compound_words():
    tokens = tokenize("Kỹ thuật lập trình, cấu trúc dữ liệu!")
    assert tokens == ["kỹ_thuật", "lập_trình", "cấu_trúc", "dữ_liệu"]


def test_tokenize_empty():
    assert tokenize("") == []
    assert tokenize("   ...  ") == []


def test_syllables():
    assert syllables("lập_trình") == ["lập", "trình"]
    assert syllables("nút") == ["nút"]
