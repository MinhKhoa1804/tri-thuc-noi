"""Gom câu hỏi của học viên thành các chủ đề theo cụm từ khoá chung.

Người trình bày: Khoa. Giải thích chi tiết: docs/giai_thich/analytics.md

Ý tưởng (tham lam, giống bài toán phủ tập hợp):
1. Mỗi câu hỏi -> tập các cụm từ khoá trong câu ("ngăn xếp", "hàng đợi"...), đã bỏ từ hỏi, hư từ.
2. Chọn cụm có điểm cao nhất (số câu khác nhau chứa cụm x số âm tiết) làm một chủ đề, lấy các câu đó ra.
3. Lặp lại với những câu còn lại, tới khi không còn cụm nào có từ 2 câu.
4. Câu còn sót mà được hỏi nhiều lần thì chính câu đó là một chủ đề.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from functools import lru_cache
from itertools import groupby

from app.modules.ingest.vn_text import fix_unicode, normalize, remove_accents, tokenize

MAX_SYLLABLES = 4  # đủ cho "danh sách liên kết", "cơ sở dữ liệu"
MIN_QUESTIONS = 2  # một câu lẻ thì chưa gọi là chủ đề
MAX_SAMPLES = 3

# Từ không nói lên chủ đề: từ hỏi, hư từ, và từ chung chung hay gặp trong câu hỏi học tập.
_STOPWORDS = frozenset(
    normalize(word)
    for word in """
    là, gì, nào, sao, ai, đâu, bao, bao nhiêu, mấy, khi nào, thế nào, như thế nào, ra sao, tại sao, vì sao,
    bao giờ, có, không, được, bị, phải, cần, nên, hãy, thể, có thể, cho, của, và, hoặc, hay, với, từ, đến,
    tới, trong, ngoài, trên, dưới, ở, tại, về, theo, bằng, để, do, vì, nếu, thì, mà, nhưng, cũng, đã, đang, sẽ,
    vẫn, còn, rất, hơn, nhất, lại, ra, vào, lên, đi, làm, dùng, sử dụng, xảy ra, gồm, bao gồm,
    một, hai, ba, các, những, mỗi, mọi, cả, tất cả, nhiều, ít, vài, này, đó, kia, ấy, khi, lúc, lần, việc, sự,
    cái, chiếc, loại, kiểu, cách, bước, phần, điểm, em, tôi, mình, bạn, thầy, cô, ạ, nhé, vậy, thế, như,
    giữa, nhau, khác, khác nhau, giống, giống nhau, so sánh, so, phân biệt, trình bày, giải thích, nêu, cho biết,
    hiểu, biết, viết, tính, tìm, định nghĩa, khái niệm, ý nghĩa, ví dụ, minh hoạ, tác dụng, vai trò, đặc điểm,
    ưu điểm, nhược điểm, ưu, nhược, ưu nhược điểm, nguyên lý, nguyên tắc, hoạt động, thực hiện, cài đặt, khái quát,
    trường hợp, vấn đề, câu, câu hỏi, bài, môn, môn học, học phần, chương, trang, tài liệu, giáo trình, thuật toán, giải thuật,
    phương pháp, chương trình, câu lệnh, lệnh, độ phức tạp, phức tạp, độ, thời gian, bộ nhớ, nhanh, chậm, tốt, xấu,
    lớn, nhỏ, đúng, sai, cơ bản, đơn giản, thường, luôn, trước, sau, đầu, cuối, giúp, gọi, xin, hỏi, thực tế
    """.replace("\n", " ").split(",")
)


@dataclass(frozen=True)
class Topic:
    topic: str
    count: int
    sample_questions: list[str]


def _is_bare(question: str) -> bool:
    """Câu gõ hoàn toàn không dấu, kiểu "ngan xep la gi"."""
    return question == remove_accents(question)


def _is_stopword(word: str) -> bool:
    # "để làm gì" không có trong danh sách nhưng cả ba âm tiết đều là từ dừng
    return word in _STOPWORDS or all(syllable in _STOPWORDS for syllable in word.split())


def _keyword_runs(question: str) -> Iterator[list[str]]:
    """Cắt câu tại các từ dừng, trả về từng dãy từ khoá liền nhau."""
    text = normalize(question)
    if _is_bare(text):
        # Không bỏ từ dừng ở đây: mất dấu thì "con" là "còn" hay "con (trỏ)", "de" là "để" hay "đệ (quy)"
        # không phân biệt được. Cụm vô nghĩa bị loại ở group_questions
        yield re.findall(r"\w+", text)
        return
    # normalize lần nữa vì underthesea đổi "khoá" về kiểu cũ "khóa"
    words = [normalize(token.replace("_", " ")) for token in tokenize(text)]
    for is_stopword, run in groupby(words, key=_is_stopword):
        if not is_stopword:
            yield list(run)


@lru_cache(maxsize=4096)  # tách từ là bước chậm nhất; câu hỏi cũ thì không đổi
def _phrases(question: str) -> dict[str, str]:
    """Các cụm từ khoá của một câu hỏi: {khoá không dấu: cụm từ như trong câu}.

    Khoá bỏ dấu để "ngan xep la gi" và "Ngăn xếp là gì?" vào cùng chủ đề.
    Lấy mọi cụm 2 đến MAX_SYLLABLES ÂM TIẾT liền nhau chứ không theo ranh giới từ, vì bộ tách từ cắt
    không đều: "hàm đệ quy" có lúc thành "hàm_đệ" + "quy". Riêng một âm tiết đứng lẻ thì phải là một
    từ trọn vẹn, nếu không "xếp" sẽ gộp nhầm "ngăn xếp" với "sắp xếp".
    """
    found: dict[str, str] = {}
    for run in _keyword_runs(question):
        phrases = [word for word in run if " " not in word and len(word) > 1 and not word.isdigit()]
        syllables = " ".join(run).split()
        for size in range(2, MAX_SYLLABLES + 1):
            for start in range(len(syllables) - size + 1):
                phrases.append(" ".join(syllables[start : start + size]))
        found.update((remove_accents(phrase), phrase) for phrase in phrases)
    return found


def _label(key: str, chosen: list[tuple[str, dict[str, str]]]) -> str:
    """Tên hiển thị: cách viết phổ biến nhất trong các câu hỏi, ưu tiên cách viết có dấu."""
    seen: Counter[str] = Counter()
    for question, phrases in chosen:
        phrase = phrases[key]
        # Lấy lại chữ hoa/thường người dùng gõ, để "sql" hiện là "SQL"
        match = re.search(re.escape(phrase), " ".join(fix_unicode(question).split()), re.IGNORECASE)
        seen[match.group() if match else phrase] += 1
    name = max(seen, key=lambda s: (s != remove_accents(s), seen[s], s.isupper(), s))
    return name[0].upper() + name[1:]


def _score(key: str, count: int) -> int:
    """Điểm chọn chủ đề = số câu hỏi khác nhau x số âm tiết.

    Chỉ đếm số câu thì cụm ngắn luôn thắng: "nhị phân" sẽ gộp "cây nhị phân" với "tìm kiếm nhị phân".
    """
    return count * (key.count(" ") + 1)


def group_questions(questions: list[str], limit: int) -> list[Topic]:
    """Các chủ đề được hỏi nhiều nhất, nhiều câu trước.

    Câu hỏi lặp lại được đếm vào `count`, nhưng khi chọn chủ đề chỉ tính một lần. Nếu không, một câu
    được hỏi 5 lần sẽ tự lập chủ đề riêng từ cụm dài nhất của nó ("quy tính giai thừa").
    Với n câu hỏi, c cụm dùng chung và k chủ đề: O(n) để lập bảng (mỗi câu có số cụm giới hạn),
    O(k·c) để chọn, O(n) cho mọi lần gỡ câu đã xếp.
    """
    repeats: Counter[str] = Counter()  # câu đã chuẩn hoá -> số lần được hỏi
    original: dict[str, str] = {}  # câu đã chuẩn hoá -> cách viết để hiển thị
    for question in questions:
        key = normalize(question).rstrip(" ?!.")
        repeats[key] += 1
        original.setdefault(key, question)
    texts, counts = list(original.values()), list(repeats.values())  # cùng thứ tự xuất hiện

    phrases = [_phrases(text) for text in texts]
    # Câu không dấu chỉ được nhập vào chủ đề có trong câu có dấu, không tự lập chủ đề ("dung de lam gi")
    accented = {key for text, keys in zip(texts, phrases, strict=True) if not _is_bare(text) for key in keys}
    members: dict[str, set[int]] = defaultdict(set)  # khoá -> số thứ tự các câu chứa cụm đó
    for i, keys in enumerate(phrases):
        for key in accented.intersection(keys):
            members[key].add(i)

    topics: list[Topic] = []
    left = set(range(len(texts)))
    while True:
        members = {key: ids for key, ids in members.items() if len(ids) >= MIN_QUESTIONS}
        if not members:
            break
        # Vế cuối chỉ để kết quả luôn giống nhau giữa các lần chạy
        best = max(members, key=lambda key: (_score(key, len(members[key])), key.count(" "), key))
        chosen = sorted(members[best])
        for i in chosen:
            left.remove(i)
            for key in phrases[i]:
                if key in members:
                    members[key].discard(i)
        name = _label(best, [(texts[i], phrases[i]) for i in chosen])
        samples = [texts[i] for i in chosen[:MAX_SAMPLES]]
        topics.append(Topic(name, sum(counts[i] for i in chosen), samples))

    # Câu không chung cụm nào với câu khác nhưng được hỏi nhiều lần: chính câu đó là chủ đề
    for i in sorted(left):
        if counts[i] >= MIN_QUESTIONS and phrases[i]:
            topics.append(Topic(texts[i], counts[i], [texts[i]]))
    return sorted(topics, key=lambda topic: -topic.count)[:limit]
