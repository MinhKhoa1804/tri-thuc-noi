"""Câu hỏi gợi ý cho trang Hỏi trợ lý. Người trình bày: Nguyễn Đức Anh.

Chỉ gợi ý câu mà học liệu có định nghĩa: lấy tên tài liệu và thẻ ghi nhớ đã công bố. Không lấy câu hỏi của người
khác, vì câu hỏi là dữ liệu riêng của họ.
"""

from __future__ import annotations

import random
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.auth.models import User
from app.modules.ingest.vn_text import normalize
from app.modules.library.models import Document, DocumentVersion, PageText
from app.modules.library.permissions import allowed_version_ids
from app.modules.study.models import StudyCard, StudySet

LIMIT = 4
_FIRST_PAGES = 3  # khái niệm chính của tài liệu thường được định nghĩa ngay những trang đầu
_MAX_WORDS = 6  # tên dài hơn thường là tên giáo trình, không phải khái niệm
_PARENTHESES = re.compile(r"\s*\([^)]*\)")


def defines(text: str, term: str) -> bool:
    """Văn bản có câu dạng "<khái niệm> ... là ..." không? O(độ dài văn bản).

    Cho phép vài chữ chen giữa, ví dụ "Hàng đợi (queue) là", nhưng không vượt qua dấu hết câu.
    """
    name = normalize(_PARENTHESES.sub("", term)).strip()
    if not name:
        return False
    return re.search(rf"(?<!\w){re.escape(name)}(?!\w)[^.!?;:]{{0,60}}?\blà\b", normalize(text)) is not None


def suggest(db: Session, user: User, course_id: int | None) -> list[str]:
    """Tối đa 4 câu, chọn ngẫu nhiên, chỉ từ tài liệu người hỏi được xem."""
    versions = allowed_version_ids(db, user, course_id)
    pages: dict[str, str] = {}
    rows = db.execute(
        select(Document.title, PageText.text)
        .join(DocumentVersion, DocumentVersion.document_id == Document.id)
        .join(PageText, PageText.version_id == DocumentVersion.id)
        .where(DocumentVersion.id.in_(versions), PageText.page_no <= _FIRST_PAGES)
        .order_by(PageText.version_id, PageText.page_no)
    )
    for title, text in rows:
        pages[title] = f"{pages.get(title, '')}\n{text}"
    terms = [title for title, text in pages.items() if len(title.split()) <= _MAX_WORDS and defines(text, title)]
    terms += db.scalars(
        select(StudyCard.term)
        .join(StudySet, StudySet.id == StudyCard.set_id)
        .where(StudySet.version_id.in_(versions), StudySet.published, StudySet.status == "ready")
    )
    unique = list({normalize(term): term for term in terms}.values())
    return [f"{term} là gì?" for term in random.sample(unique, min(LIMIT, len(unique)))]
