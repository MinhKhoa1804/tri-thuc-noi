"""Chỉ mục ngược + xếp hạng BM25 — PHẦN CỐT LÕI, nhóm tự viết, không dùng thư viện tìm kiếm.

Người trình bày: Trần Vũ Hưng. Giải thích: docs/giai_thich/bm25.md

Ý tưởng: thay vì đọc lại mọi trang mỗi lần tìm, ta lập sẵn "mục lục từ khoá" như ở cuối sách:
mỗi từ trỏ tới danh sách trang chứa nó. Khi tìm chỉ cần mở đúng các dòng của những từ trong
truy vấn. Đơn vị xếp hạng là một TRANG, để kết quả chỉ được tới số trang.

Công thức BM25 (k1 = 1.5, b = 0.75):
    score(D,Q) = Σ w(q) * IDF(q) * f(q,D)*(k1+1) / (f(q,D) + k1*(1 - b + b*|D|/avgdl))
    IDF(q) = ln( (N - n(q) + 0.5) / (n(q) + 0.5) + 1 )
trong đó f(q,D) là số lần từ q xuất hiện ở trang D, |D| là số âm tiết của trang, avgdl là độ dài
trung bình, N là số trang, n(q) là số trang chứa q. w(q) là trọng số nhóm thêm vào để ưu tiên
khớp có dấu (xem query_terms).
"""

from __future__ import annotations

import heapq
import json
import math
import os
import re
import threading
from collections import Counter
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

from app.contracts import Page, SearchHit
from app.modules.ingest.vn_text import fix_unicode, normalize, remove_accents, tokenize

# Một âm tiết là dãy chữ và số liền nhau; giữ "c++" và "c#" vì là tên ngôn ngữ lập trình
_SYLLABLE = re.compile(r"[^\W_]+(?:\+\+|#)?")

PLAIN = "~"  # tiền tố của từ đã bỏ dấu, để "~ban" không lẫn với "ban" viết đúng chính tả
MAX_WORD = 4  # từ ghép dài nhất được lập chỉ mục: "cơ sở dữ liệu" có 4 âm tiết
PLAIN_WEIGHT = 0.3  # truy vấn có dấu mà chỉ khớp không dấu thì được ít điểm hơn

_FILE_NAME = "bm25.json"
_FORMAT = 1

PageKey = tuple[int, int]  # (version_id, page_no)


# ---------- Từ văn bản tới các mục từ (term) ----------


def split_syllables(text: str) -> list[str]:
    """ "Sắp xếp, C++!" -> ["sắp", "xếp", "c++"]. O(n)."""
    return _SYLLABLE.findall(normalize(text))


def find_compounds(text: str) -> list[str]:
    """Các từ ghép trong văn bản: "thuật toán sắp xếp" -> ["thuật_toán", "sắp_xếp"].

    Đây là bước chậm nhất khi lập chỉ mục (mô hình tách từ), nên kết quả được lưu lại.
    """
    words = ("_".join(split_syllables(token.replace("_", " "))) for token in tokenize(text))
    return [w for w in words if 1 <= w.count("_") < MAX_WORD]


@lru_cache(maxsize=50_000)
def _plain(word: str) -> str:
    """Dạng bỏ dấu của một từ. Nhớ lại kết quả vì cùng một từ lặp lại ở rất nhiều trang."""
    return PLAIN + remove_accents(word)


def count_terms(text: str, compounds: list[str]) -> tuple[Counter[str], int]:
    """Đếm mọi mục từ của một trang; trả về (số lần xuất hiện, độ dài trang). O(n).

    Mỗi trang được lập chỉ mục theo bốn loại mục từ:
        "sắp"        âm tiết có dấu         "~sap"       âm tiết bỏ dấu
        "sắp_xếp"    từ ghép có dấu         "~sap_xep"   từ ghép bỏ dấu
    Loại bỏ dấu giúp gõ "sap xep" vẫn tìm được, và cứu các trang OCR bị sai dấu.
    """
    syllables = split_syllables(text)
    counts = Counter(syllables)
    counts.update(compounds)
    for word, count in list(counts.items()):
        counts[_plain(word)] += count  # "bán" và "bàn" cùng cộng vào "~ban"
    return counts, len(syllables)


def query_terms(query: str) -> dict[str, float]:
    """Các mục từ cần tra cho một truy vấn, kèm trọng số.

    - Gõ KHÔNG dấu: chỉ tra dạng bỏ dấu, trọng số 1.
    - Gõ CÓ dấu: tra dạng có dấu với trọng số 1, và dạng bỏ dấu với trọng số 0.3. Trang viết
      đúng "bàn" được cả hai phần điểm nên đứng trên trang chỉ có "bán" hay "ban".

    Truy vấn không qua bộ tách từ, vì bộ tách từ không hiểu chữ không dấu. Thay vào đó, ghép thử
    mọi cụm 1 đến 4 âm tiết liền nhau; cụm nào không phải từ thật thì không có trong chỉ mục
    nên không ảnh hưởng gì.
    """
    syllables = split_syllables(query)
    plain = remove_accents(" ".join(syllables)).split()
    has_accents = plain != syllables
    terms: dict[str, float] = {}
    for size in range(1, MAX_WORD + 1):
        for i in range(len(syllables) - size + 1):
            if has_accents:
                terms["_".join(syllables[i : i + size])] = 1.0
            terms[PLAIN + "_".join(plain[i : i + size])] = PLAIN_WEIGHT if has_accents else 1.0
    return terms


# ---------- Chỉ mục ----------


@dataclass
class _IndexedPage:
    """Những gì cần lưu để hiển thị kết quả, gỡ trang, và dựng lại chỉ mục từ đĩa."""

    version_id: int
    page_no: int
    title: str
    text: str
    compounds: list[str]
    length: int = 0


class BM25Index:
    """Chỉ mục ngược trong bộ nhớ.

    _postings: từ -> {trang: số lần xuất hiện}. Đây chính là chỉ mục ngược.
    _versions: phiên bản -> các trang của nó, để gỡ nhanh cả một phiên bản.

    An toàn khi nhiều luồng cùng dùng: luồng nền thêm trang trong lúc máy chủ web đang tìm.
    Bước tách từ (chậm) nằm ngoài khoá, nên lập chỉ mục không làm người dùng phải chờ.
    """

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self._postings: dict[str, dict[PageKey, int]] = {}
        self._pages: dict[PageKey, _IndexedPage] = {}
        self._versions: dict[int, list[PageKey]] = {}
        self._total_length = 0  # tổng độ dài mọi trang, để tính avgdl trong O(1)
        self._lock = threading.RLock()

    def __len__(self) -> int:
        return len(self._pages)

    def version_ids(self) -> set[int]:
        with self._lock:
            return set(self._versions)

    def add_pages(self, pages: list[Page], document_title: str) -> None:
        """Thêm các trang của một phiên bản. Phiên bản đã có trong chỉ mục thì được thay thế.

        O(T), với T là tổng số từ của các trang.
        """
        entries = [
            _IndexedPage(p.version_id, p.page_no, document_title, p.text, find_compounds(p.text))
            for p in pages
            if p.text.strip()
        ]
        with self._lock:
            for version_id in {p.version_id for p in pages}:
                self.remove_version(version_id)
            self._insert(entries)

    def _insert(self, entries: list[_IndexedPage]) -> None:
        for page in entries:
            key = (page.version_id, page.page_no)
            counts, page.length = count_terms(page.text, page.compounds)
            for term, count in counts.items():
                self._postings.setdefault(term, {})[key] = count
            self._pages[key] = page
            self._versions.setdefault(page.version_id, []).append(key)
            self._total_length += page.length

    def remove_version(self, version_id: int) -> None:
        """Gỡ toàn bộ trang của một phiên bản. O(T): đếm lại từ của trang để biết cần gỡ ở đâu."""
        with self._lock:
            for key in self._versions.pop(version_id, []):
                page = self._pages.pop(key)
                self._total_length -= page.length
                for term in count_terms(page.text, page.compounds)[0]:
                    pages_with_term = self._postings[term]
                    del pages_with_term[key]
                    if not pages_with_term:
                        del self._postings[term]

    def _idf(self, term: str) -> float:
        """Từ càng hiếm thì càng đáng giá; từ không có ở trang nào có giá trị cao nhất. O(1)."""
        found = len(self._postings.get(term, ()))
        return math.log((len(self._pages) - found + 0.5) / (found + 0.5) + 1)

    def coverage(self, words: set[str], texts: list[str]) -> float:
        """Các đoạn văn nhắc tới bao nhiêu phần (0 đến 1) của `words`, từ hiếm được tính nặng hơn.

        `words` là các âm tiết viết thường. Tất cả đều không dấu thì so theo dạng bỏ dấu. O(độ dài đoạn).
        """
        known = {syllable for text in texts for syllable in split_syllables(text)}
        prefix = ""
        if all(remove_accents(word) == word for word in words):
            known, prefix = {remove_accents(word) for word in known}, PLAIN
        with self._lock:
            value = {word: self._idf(prefix + word) for word in words}
        return sum(value[word] for word in words & known) / (sum(value.values()) or 1)

    def search(
        self, query: str, k: int = 10, allowed_versions: set[int] | None = None
    ) -> list[SearchHit]:
        """Trả về tối đa k trang, điểm giảm dần.

        allowed_versions: chỉ xét các phiên bản người dùng được xem; None là không giới hạn.
        Lọc NGAY khi cộng điểm: nếu lấy k kết quả rồi mới lọc thì có thể bị thiếu kết quả.

        O(P + m log k): P là tổng độ dài các danh sách trang của từ trong truy vấn,
        m là số trang có điểm. Không phụ thuộc trực tiếp vào tổng số trang.
        """
        with self._lock:
            if not self._pages:
                return []
            average = self._total_length / len(self._pages) or 1
            scores: dict[PageKey, float] = {}
            for term, weight in query_terms(query).items():
                postings = self._postings.get(term)
                if not postings:
                    continue
                idf = self._idf(term)
                for key, count in postings.items():
                    if allowed_versions is not None and key[0] not in allowed_versions:
                        continue
                    length_ratio = self._pages[key].length / average
                    saturation = count + self.k1 * (1 - self.b + self.b * length_ratio)
                    scores[key] = scores.get(key, 0.0) + (
                        weight * idf * count * (self.k1 + 1) / saturation
                    )
            # Chọn k điểm cao nhất bằng heap, không cần sắp xếp tất cả. Bằng điểm thì theo thứ tự trang
            best = heapq.nsmallest(k, scores.items(), key=lambda item: (-item[1], item[0]))
            found_pages = [(self._pages[key], score) for key, score in best]

        syllables = split_syllables(query)
        return [
            SearchHit(
                version_id=page.version_id,
                document_title=page.title,
                page_no=page.page_no,
                score=round(score, 4),
                snippet=make_snippet(page.text, syllables),
            )
            for page, score in found_pages
        ]

    def save(self, directory: Path) -> None:
        """Ghi ra đĩa. Chỉ lưu văn bản và từ ghép; danh sách trang dựng lại được nhanh khi đọc.

        Ghi vào tệp tạm rồi đổi tên, để mất điện giữa chừng không làm hỏng tệp cũ.
        """
        with self._lock:
            pages = [asdict(page) for page in self._pages.values()]
        directory.mkdir(parents=True, exist_ok=True)
        temporary = directory / (_FILE_NAME + ".tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump({"format": _FORMAT, "pages": pages}, file, ensure_ascii=False)
        os.replace(temporary, directory / _FILE_NAME)

    @classmethod
    def load(cls, directory: Path) -> BM25Index:
        """Đọc từ đĩa; chưa có tệp thì trả về chỉ mục rỗng. Tệp hỏng thì ném ValueError."""
        index = cls()
        path = directory / _FILE_NAME
        if not path.is_file():
            return index
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data["format"] != _FORMAT:
                raise ValueError("khác phiên bản định dạng")
            index._insert([_IndexedPage(**page) for page in data["pages"]])
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"Tệp chỉ mục {path} không dùng được") from exc
        return index


# ---------- Đoạn trích ----------


def _find_matches(text: str, query_tokens: list[str]) -> list[tuple[int, int, str]]:
    """Vị trí các âm tiết khớp truy vấn: [(đầu, cuối, âm tiết của truy vấn)]. O(n).

    Truy vấn có dấu thì tô chữ khớp đúng dấu; cả trang không có chữ nào như vậy (trang OCR sai
    dấu chẳng hạn) mới tô chữ khớp không dấu.
    """
    words = [(m.start(), m.end(), m.group().lower()) for m in _SYLLABLE.finditer(text)]
    wanted = set(query_tokens)
    wanted_plain = {remove_accents(token) for token in wanted}
    if wanted != wanted_plain:
        exact = [word for word in words if word[2] in wanted]
        if exact:
            return exact
    plain = ((start, end, remove_accents(word)) for start, end, word in words)
    return [word for word in plain if word[2] in wanted_plain]


def _best_window(matches: list[tuple[int, int, str]], width: int) -> tuple[int, int]:
    """Đoạn không quá `width` ký tự chứa nhiều từ KHÁC NHAU của truy vấn nhất.

    Cửa sổ trượt hai con trỏ: `right` chỉ tiến, `left` chỉ tiến, nên O(số chỗ khớp).
    """
    inside: Counter[str] = Counter()
    left = 0
    best_rank, best = (0, 0), (matches[0][0], matches[0][1])
    for right, (_, end, word) in enumerate(matches):
        inside[word] += 1
        while left < right and end - matches[left][0] > width:
            inside[matches[left][2]] -= 1
            left += 1
        rank = (sum(1 for count in inside.values() if count > 0), right - left + 1)
        if rank > best_rank:
            best_rank, best = rank, (matches[left][0], end)
    return best


def make_snippet(text: str, query_tokens: list[str], width: int = 200) -> str:
    """Cắt đoạn khoảng `width` ký tự chứa nhiều từ khoá nhất, bọc từ khoá bằng <mark>.

    Kết quả là văn bản thuần xen thẻ <mark>, KHÔNG phải HTML an toàn: nội dung tài liệu có thể
    chứa "<stdio.h>" hay "<script>". Giao diện phải tự tách theo <mark>, không chèn thẳng vào trang.
    """
    # Tài liệu có sẵn chữ "<mark>" thì bỏ đi, để chỉ còn thẻ do hàm này thêm vào
    text = re.sub(r"</?mark>", "", " ".join(fix_unicode(text).split()))
    matches = _find_matches(text, query_tokens)
    if matches:
        first, last = _best_window(matches, width)
    else:
        first = last = 0
    # Nới đều hai bên cho đủ `width`, rồi lùi vào ranh giới từ để không cắt giữa chữ
    margin = max(0, width - (last - first)) // 2
    start, end = max(0, first - margin), min(len(text), last + margin)
    if start > 0:
        start = min(text.find(" ", start, first) + 1 or first, first)
    if end < len(text):
        end = max(text.rfind(" ", last, end), last)

    parts: list[str] = ["… " if start > 0 else ""]
    position = start
    for begin, stop, _ in matches:
        if begin < start or stop > end:
            continue
        gap = text[position:begin]
        if gap == " " and parts[-1] == "</mark>":
            parts[-1] = " "  # hai từ khoá liền nhau thì tô chung: <mark>sắp xếp</mark>
        else:
            parts += [gap, "<mark>"]
        parts += [text[begin:stop], "</mark>"]
        position = stop
    parts += [text[position:end], " …" if end < len(text) else ""]
    return "".join(parts)
