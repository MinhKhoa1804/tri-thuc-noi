// Lịch sử trò chuyện của chính người dùng; trên điện thoại thu gọn thành một nút.
import { useState } from "react";
import LoadError from "./LoadError.jsx";

function timeLabel(iso) {
  const date = new Date(iso);
  const sameDay = date.toDateString() === new Date().toDateString();
  return sameDay
    ? date.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" })
    : date.toLocaleDateString("vi-VN");
}

export default function ConversationList({ items, error, onRetry, activeId, onNew, onOpen, onDelete }) {
  const [expanded, setExpanded] = useState(false);
  const [confirmingId, setConfirmingId] = useState(null);

  return (
    <aside className="card ask-history" aria-label="Lịch sử trò chuyện">
      <button
        type="button"
        className="btn btn-primary btn-sm"
        onClick={() => {
          setExpanded(false);
          onNew();
        }}
      >
        + Cuộc trò chuyện mới
      </button>
      <button
        type="button"
        className="btn btn-secondary btn-sm ask-history-toggle"
        aria-expanded={expanded}
        onClick={() => setExpanded((prev) => !prev)}
      >
        {expanded ? "Ẩn lịch sử" : "Xem lịch sử"}
      </button>

      <div className={`ask-history-body ${expanded ? "open" : ""}`}>
        <h2>Gần đây</h2>
        {error && <LoadError message={error} onRetry={onRetry} />}
        {!error && items?.length === 0 && (
          <p className="muted field-hint">Chưa có cuộc trò chuyện nào.</p>
        )}
        <ul className="ask-history-list">
          {items?.map((item) => (
            <li key={item.id} className={`ask-history-item ${item.id === activeId ? "active" : ""}`}>
              <button
                type="button"
                className="ask-history-open"
                title={item.title}
                aria-current={item.id === activeId ? "true" : undefined}
                onClick={() => {
                  setExpanded(false);
                  onOpen(item.id);
                }}
              >
                <span className="ask-history-title">{item.title}</span>
                <span className="ask-history-time">{timeLabel(item.updated_at)}</span>
              </button>
              <button
                type="button"
                className="ask-history-delete"
                aria-label={`Xoá cuộc trò chuyện: ${item.title}`}
                onClick={() => setConfirmingId((prev) => (prev === item.id ? null : item.id))}
              >
                ×
              </button>
              {confirmingId === item.id && (
                <div className="ask-history-confirm">
                  <span className="muted">Xoá khỏi lịch sử của bạn? Giảng viên vẫn xem lại được câu hỏi.</span>
                  <button
                    type="button"
                    className="btn btn-danger btn-sm"
                    onClick={() => {
                      setConfirmingId(null);
                      onDelete(item.id);
                    }}
                  >
                    Xoá
                  </button>
                  <button type="button" className="btn btn-secondary btn-sm" onClick={() => setConfirmingId(null)}>
                    Thôi
                  </button>
                </div>
              )}
            </li>
          ))}
        </ul>
      </div>
    </aside>
  );
}
