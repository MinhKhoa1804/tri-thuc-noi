"""Xử lý một phiên bản tài liệu: đọc tệp, lưu văn bản từng trang, cập nhật trạng thái.

Người trình bày: Ngô Đức Hải.

Trạng thái:  pending --> processing --> ready
                ^            |
                |            +--> failed   (error ghi lý do cho giảng viên)
                +--- xử lý lại (reprocess) hoặc máy chủ khởi động lại giữa chừng
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session, sessionmaker

from app.modules.ingest import office
from app.modules.ingest.extract import Cancelled, ExtractError, extract
from app.modules.ingest.ocr import OcrUnavailable
from app.modules.library import storage
from app.modules.library.models import DocumentVersion, PageText
from app.modules.rag import index as rag
from app.modules.search import service as search

logger = logging.getLogger(__name__)


def _finish(db: Session, version_id: int, path: str, error: str | None) -> bool:
    """Ghi trạng thái cuối. Trả về False nếu phiên bản đã bị xoá trong lúc đang xử lý.

    Chỉ tìm theo id là chưa đủ: SQLite cấp lại id của phiên bản vừa xoá cho tệp tải lên sau, nên nội
    dung của tài liệu cũ có thể ghi nhầm vào tài liệu mới. Tên tệp trên đĩa là ngẫu nhiên, không bao
    giờ trùng, nên so thêm đường dẫn là nhận ra đúng phiên bản.
    """
    changed = db.execute(
        update(DocumentVersion)
        .where(DocumentVersion.id == version_id, DocumentVersion.file_path == path)
        .values(status="failed" if error else "ready", error=error)
    )
    return changed.rowcount == 1


def _claim(db: Session, version_id: int) -> str | None:
    """Nhận việc: pending -> processing trong MỘT câu lệnh, rồi trả về đường dẫn tệp.

    Nhờ điều kiện status = 'pending' nằm ngay trong câu UPDATE, hai luồng cùng nhận một việc
    thì chỉ một luồng thành công; luồng kia nhận None.
    """
    path = db.scalar(
        update(DocumentVersion)
        .where(DocumentVersion.id == version_id, DocumentVersion.status == "pending")
        .values(status="processing", error=None)
        .returning(DocumentVersion.file_path)
    )
    db.commit()
    return path


def process_version(
    version_id: int,
    sessions: sessionmaker[Session],
    should_stop: Callable[[], bool] = lambda: False,
) -> None:
    """Xử lý trọn một phiên bản. Không ném lỗi ra ngoài: mọi lỗi đều ghi vào trạng thái."""
    with sessions() as db:
        path = _claim(db, version_id)
    if path is None:
        return

    # Xử lý lại bản mới nhất: đưa bản trước đó vào chỉ mục để tài liệu vẫn tìm được trong lúc chờ
    _refresh_indexes(sessions, should_stop)

    # Đọc tệp có thể mất nhiều phút, nên không giữ kết nối CSDL trong lúc này
    pages, error = [], None
    try:
        source = storage.full_path(path)
        preview = office.make_preview(source, should_stop)
        if should_stop():
            return  # việc đổi sang PDF bị ngắt giữa chừng, lần khởi động sau sẽ làm lại
        # DOCX đọc từ bản PDF để số trang là số trang thật. PPTX vẫn đọc từ tệp gốc vì cần cả ghi chú,
        # và mỗi slide vốn đã là một trang.
        pages = extract(preview if preview and source.suffix == ".docx" else source, version_id, should_stop)
        if not any(page.text for page in pages):
            error = "Không đọc được chữ nào trong tệp"
        else:
            search.add_version(version_id, pages)
            rag.add_version(pages, should_stop)
    except Cancelled:
        return  # để nguyên 'processing', lần khởi động sau sẽ làm lại
    except (ExtractError, OcrUnavailable) as exc:
        logger.warning("Phiên bản %s: %s", version_id, exc, exc_info=exc.__cause__)
        error = str(exc)
    except Exception:
        logger.exception("Lỗi không lường trước khi xử lý phiên bản %s", version_id)
        error = "Lỗi hệ thống khi xử lý tệp"

    with sessions() as db:
        # Ghi trạng thái trước: câu UPDATE giữ khoá ghi, nên không ai xoá được phiên bản này trước khi commit.
        # Người khác chỉ thấy "ready" sau khi commit, lúc đó văn bản cũng đã có đủ.
        if _finish(db, version_id, path, error):
            # Xoá kết quả cũ (khi xử lý lại) và ghi kết quả mới trong cùng một giao dịch
            db.execute(delete(PageText).where(PageText.version_id == version_id))
            if error is None:
                db.add_all(
                    PageText(version_id=p.version_id, page_no=p.page_no, text=p.text, from_ocr=p.from_ocr)
                    for p in pages
                )
            db.commit()
        else:
            storage.remove(path)  # bản xem trước có thể được tạo sau khi tài liệu bị xoá
            logger.info("Phiên bản %s không còn, bỏ qua kết quả", version_id)
    _refresh_indexes(sessions, should_stop)  # gỡ bản cũ khỏi chỉ mục


def _refresh_indexes(sessions: sessionmaker[Session], should_stop: Callable[[], bool]) -> None:
    search.refresh(sessions, should_stop)
    rag.refresh(sessions, should_stop)


def unfinished_versions(db: Session) -> list[int]:
    """Việc còn dở khi máy chủ tắt: đưa 'processing' về 'pending' và trả về mọi việc đang chờ."""
    db.execute(
        update(DocumentVersion).where(DocumentVersion.status == "processing").values(status="pending")
    )
    db.commit()
    waiting = select(DocumentVersion.id).where(DocumentVersion.status == "pending")
    return list(db.scalars(waiting.order_by(DocumentVersion.id)))


def request_reprocess(db: Session, version: DocumentVersion) -> bool:
    """Đưa phiên bản về hàng đợi. Trả về False nếu nó đang chờ hoặc đang xử lý."""
    changed = db.execute(
        update(DocumentVersion)
        .where(DocumentVersion.id == version.id, DocumentVersion.status.in_(["ready", "failed"]))
        .values(status="pending", error=None)
    )
    db.commit()
    return changed.rowcount == 1
