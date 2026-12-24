// Khung hiển thị trích dẫn nguồn tương ứng với số [i] người dùng bấm.
import { Link } from "react-router-dom";

export default function CitationPanel({
  citations = [],
  selectedIndex = null,
  onSelect,
  onClose,
  panelRef,
}) {
  const activeIndex =
    selectedIndex !== null && selectedIndex >= 0 && selectedIndex < citations.length
      ? selectedIndex
      : null;
  const activeCitation = activeIndex !== null ? citations[activeIndex] : null;

  return (
    <aside ref={panelRef} className="card citation-panel" aria-label="Khung trích dẫn nguồn">
      <div className="citation-panel-header">
        <h2>Trích dẫn nguồn</h2>
        {activeCitation && onClose && (
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={onClose}
          >
            Đóng
          </button>
        )}
      </div>

      {!activeCitation ? (
        <p className="muted citation-empty">
          Bấm vào số nguồn như <code>[1]</code>, <code>[2]</code> trong câu trả
          lời để xem tên tài liệu, số trang và đoạn trích gốc.
        </p>
      ) : (
        <div className="citation-detail">
          {citations.length > 1 && (
            <div className="citation-tabs" role="tablist" aria-label="Chọn nguồn">
              {citations.map((cit, idx) => (
                <button
                  key={`${cit.version_id}-${cit.page_no}-${idx}`}
                  type="button"
                  role="tab"
                  aria-selected={idx === activeIndex}
                  className={`citation-chip ${idx === activeIndex ? "active" : ""}`}
                  onClick={() => onSelect(idx)}
                >
                  [{idx + 1}]
                </button>
              ))}
            </div>
          )}

          <div className="citation-meta">
            <span className="badge badge-accent">Nguồn [{activeIndex + 1}]</span>
            <span className="badge badge-neutral">
              Trang {activeCitation.page_no}
            </span>
          </div>

          <h3 className="citation-doc-title">{activeCitation.document_title}</h3>

          <blockquote className="citation-quote">
            {activeCitation.quote}
          </blockquote>

          <div className="citation-actions">
            {/* Mở thẻ mới: rời trang sẽ làm mất hội thoại hoặc đánh giá đang viết dở */}
            <Link
              target="_blank"
              rel="noreferrer"
              to={`/read/${activeCitation.version_id}/${activeCitation.page_no}`}
              className="btn btn-primary btn-sm"
            >
              Mở trang {activeCitation.page_no} →
            </Link>
          </div>
        </div>
      )}
    </aside>
  );
}
