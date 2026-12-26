// Một lượt hỏi đáp: câu hỏi, rồi tiến độ hoặc câu trả lời kèm nguồn.
import AnswerText from "./AnswerText.jsx";

function Progress({ turn }) {
  const label = turn.text
    ? "Đang viết tiếp..."
    : turn.pages
      ? "Đang đọc và soạn câu trả lời, có thể mất tới một phút..."
      : "Đang tìm trong học liệu...";
  return (
    <>
      <div className="chat-progress" role="status">
        <span className="chat-dots" aria-hidden="true">
          <span />
          <span />
          <span />
        </span>
        {label}
      </div>
      {!turn.text && turn.pages?.length > 0 && (
        <ul className="chat-progress-pages">
          {turn.pages.map((page) => (
            <li key={`${page.document_title}-${page.page_no}`}>
              {page.document_title}, trang {page.page_no}
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

export default function ChatTurn({ turn, courseCode, activeIndex, onSelectSource }) {
  const hidden = !turn.pending && turn.text === null; // quyền xem nguồn đã bị rút sau khi hỏi
  const notFound = !turn.pending && !hidden && !turn.found;

  return (
    <>
      <div className="chat-row chat-row-user">
        <div className="chat-bubble chat-bubble-user">
          {courseCode && <div className="chat-meta">Hỏi trong {courseCode}</div>}
          <p className="chat-user-text">{turn.question}</p>
        </div>
      </div>

      <div className="chat-row chat-row-bot">
        <img src="/logo.webp" alt="Trợ lý" className="chat-avatar" />
        <div className={`chat-bubble chat-bubble-bot ${notFound ? "chat-bubble-not-found" : ""}`}>
          {notFound && <div className="chat-meta">Chưa tìm thấy trong học liệu</div>}
          {hidden && (
            <p className="muted">
              Bạn không còn quyền xem tài liệu mà câu trả lời này trích dẫn, nên nội dung được ẩn.
            </p>
          )}
          {turn.text && (
            <AnswerText
              text={turn.text}
              citations={turn.citations}
              activeCitationIndex={activeIndex}
              onSelectCitation={onSelectSource}
            />
          )}
          {turn.pending && <Progress turn={turn} />}
          {turn.citations.length > 0 && (
            <div className="chat-sources">
              <span className="muted">Nguồn:</span>
              {turn.citations.map((cit, idx) => (
                <button
                  key={`${cit.version_id}-${cit.page_no}-${idx}`}
                  type="button"
                  className={`citation-chip ${activeIndex === idx ? "active" : ""}`}
                  onClick={() => onSelectSource(idx)}
                >
                  [{idx + 1}] {cit.document_title} (tr. {cit.page_no})
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
    </>
  );
}
