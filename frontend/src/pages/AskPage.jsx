// Trang Hỏi trợ lý (RAG): giao diện chat, trích dẫn [i] bấm được, phân biệt found=false.
import { useEffect, useRef, useState } from "react";
import * as api from "../api.js";
import AnswerText from "../components/AnswerText.jsx";
import CitationPanel from "../components/CitationPanel.jsx";

const MAX_QUESTION_LEN = 500;

const SAMPLE_QUESTIONS = [
  "Quicksort có độ phức tạp bao nhiêu?",
  "Ngăn xếp hoạt động theo nguyên lý nào?",
  "Câu lệnh JOIN trong SQL dùng để làm gì?",
  "Môn học này có thi thực hành cuối kỳ không?",
];

export default function AskPage() {
  const [courses, setCourses] = useState([]);
  const [loadingCourses, setLoadingCourses] = useState(true);
  const [coursesError, setCoursesError] = useState("");
  const [selectedCourseId, setSelectedCourseId] = useState("");

  const [messages, setMessages] = useState([]);
  const [questionInput, setQuestionInput] = useState("");
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState("");

  // Lưu tin nhắn và vị trí trích dẫn đang mở trong khung trích dẫn.
  const [activeSource, setActiveSource] = useState({ messageId: null, index: null });

  const latestFetch = useRef(0);
  const msgSeq = useRef(0);
  const threadEndRef = useRef(null);
  const panelRef = useRef(null);

  useEffect(() => {
    let active = true;
    async function loadCourses() {
      setLoadingCourses(true);
      setCoursesError("");
      try {
        const list = await api.listCourses();
        if (active) setCourses(list);
      } catch (err) {
        if (active) {
          setCoursesError(err.message || "Không tải được danh sách học phần.");
        }
      } finally {
        if (active) setLoadingCourses(false);
      }
    }
    loadCourses();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (messages.length > 0 || asking) {
      threadEndRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }, [messages.length, asking]);

  // Trên điện thoại khung trích dẫn nằm dưới hội thoại: cuộn tới để người dùng thấy nguồn vừa chọn.
  useEffect(() => {
    if (activeSource.index !== null) {
      panelRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }, [activeSource]);

  async function submitQuestion(rawText) {
    const trimmed = String(rawText ?? "").trim();
    if (!trimmed || asking) return;
    if (trimmed.length > MAX_QUESTION_LEN) {
      setError(`Câu hỏi tối đa ${MAX_QUESTION_LEN} ký tự.`);
      return;
    }

    const turn = ++latestFetch.current;
    const courseId = selectedCourseId ? Number(selectedCourseId) : undefined;

    setAsking(true);
    setError("");

    try {
      const answer = await api.ask(trimmed, courseId);
      if (turn !== latestFetch.current) return;

      const userMsgId = ++msgSeq.current;
      const botMsgId = ++msgSeq.current;
      const citations = Array.isArray(answer?.citations) ? answer.citations : [];

      setMessages((prev) => [
        ...prev,
        {
          id: userMsgId,
          role: "user",
          text: trimmed,
          courseId: courseId || null,
        },
        {
          id: botMsgId,
          role: "assistant",
          text: answer?.text || "",
          found: Boolean(answer?.found),
          citations,
        },
      ]);
      // Chỉ xoá ô nhập sau khi gửi thành công; lỗi 503/mạng vẫn giữ nguyên câu hỏi để gửi lại.
      setQuestionInput("");
      if (citations.length > 0) {
        setActiveSource({ messageId: botMsgId, index: null });
      }
    } catch (err) {
      if (turn !== latestFetch.current) return;
      // Giữ nguyên câu hỏi trong ô nhập và hiện nguyên văn detail từ API.
      setError(err.message || "Không thể gửi câu hỏi tới trợ lý.");
    } finally {
      if (turn === latestFetch.current) {
        setAsking(false);
      }
    }
  }

  function handleFormSubmit(event) {
    event.preventDefault();
    submitQuestion(questionInput);
  }

  function handleKeyDown(event) {
    // isComposing: Enter đang dùng để chốt chữ của bộ gõ tiếng Việt, chưa phải để gửi
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      submitQuestion(questionInput);
    }
  }

  function handleClearChat() {
    latestFetch.current += 1;
    setAsking(false);
    setMessages([]);
    setError("");
    setActiveSource({ messageId: null, index: null });
  }

  function handleSelectCitation(messageId, citationIndex) {
    setActiveSource({ messageId, index: citationIndex });
  }

  const activeMessage = messages.find((m) => m.id === activeSource.messageId);
  const activeCitations = activeMessage?.citations || [];
  const courseMap = Object.fromEntries(courses.map((c) => [c.id, c]));

  return (
    <div className="ask-page">
      <div className="page-header">
        <div>
          <h1>Trợ lý hỏi đáp học liệu</h1>
          <p className="muted">
            Đặt câu hỏi dựa trên học liệu được cấp quyền; bấm số nguồn{" "}
            <code>[1]</code> để đối chiếu đoạn trích gốc.
          </p>
        </div>

        <div className="ask-header-controls">
          <select
            className="search-course-select"
            aria-label="Chọn học phần khi hỏi trợ lý"
            value={selectedCourseId}
            onChange={(e) => setSelectedCourseId(e.target.value)}
            disabled={loadingCourses || asking}
          >
            <option value="">Tất cả học phần</option>
            {courses.map((course) => (
              <option key={course.id} value={course.id}>
                {course.code} — {course.name}
              </option>
            ))}
          </select>

          {messages.length > 0 && (
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={handleClearChat}
            >
              Cuộc trò chuyện mới
            </button>
          )}
        </div>
      </div>

      {coursesError && (
        <div className="alert alert-error" role="alert">
          {coursesError}
        </div>
      )}

      <div className="ask-layout">
        <section className="card ask-chat-card" aria-label="Hội thoại hỏi đáp">
          <div className="ask-thread">
            {messages.length === 0 && !asking ? (
              <div className="ask-empty">
                <h2>Bắt đầu đặt câu hỏi</h2>
                <p className="muted">
                  Trợ lý chỉ trả lời dựa trên học liệu hiện có và luôn ghi kèm
                  nguồn trích dẫn. Chọn một câu mẫu bên dưới hoặc tự nhập câu hỏi:
                </p>
                <div className="ask-samples">
                  {SAMPLE_QUESTIONS.map((sample) => (
                    <button
                      key={sample}
                      type="button"
                      className="suggestion-chip"
                      onClick={() => {
                        setQuestionInput(sample);
                        submitQuestion(sample);
                      }}
                    >
                      {sample}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg) => {
                if (msg.role === "user") {
                  const course = msg.courseId ? courseMap[msg.courseId] : null;
                  return (
                    <div key={msg.id} className="chat-row chat-row-user">
                      <div className="chat-bubble chat-bubble-user">
                        <div className="chat-meta">
                          <span>Bạn</span>
                          {course && <span className="badge badge-neutral">{course.code}</span>}
                        </div>
                        <p className="chat-user-text">{msg.text}</p>
                      </div>
                    </div>
                  );
                }

                const isNotFound = !msg.found;
                const isActiveMsg = activeSource.messageId === msg.id;

                return (
                  <div key={msg.id} className="chat-row chat-row-bot">
                    <div
                      className={`chat-bubble chat-bubble-bot ${
                        isNotFound ? "chat-bubble-not-found" : ""
                      }`}
                    >
                      <div className="chat-meta">
                        <span>Trợ lý Tri Thức Nội</span>
                        {isNotFound && (
                          <span className="badge badge-warn">
                            Chưa tìm thấy trong học liệu
                          </span>
                        )}
                      </div>

                      <AnswerText
                        text={msg.text}
                        citations={msg.citations}
                        activeCitationIndex={isActiveMsg ? activeSource.index : null}
                        onSelectCitation={(idx) => handleSelectCitation(msg.id, idx)}
                      />

                      {msg.citations.length > 0 && (
                        <div className="chat-sources">
                          <span className="muted">Nguồn:</span>
                          {msg.citations.map((cit, idx) => (
                            <button
                              key={`${cit.version_id}-${cit.page_no}-${idx}`}
                              type="button"
                              className={`citation-chip ${
                                isActiveMsg && activeSource.index === idx
                                  ? "active"
                                  : ""
                              }`}
                              onClick={() => handleSelectCitation(msg.id, idx)}
                            >
                              [{idx + 1}] {cit.document_title} (tr. {cit.page_no})
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                );
              })
            )}

            {asking && (
              <div className="chat-row chat-row-bot" role="status" aria-live="polite">
                <div className="chat-bubble chat-bubble-bot chat-bubble-loading">
                  <div className="chat-meta">
                    <span>Trợ lý Tri Thức Nội</span>
                  </div>
                  <p className="muted">
                    Đang tìm trong học liệu và soạn câu trả lời... (trợ lý chạy
                    trên CPU nên có thể mất vài chục giây)
                  </p>
                </div>
              </div>
            )}

            <div ref={threadEndRef} />
          </div>

          {error && (
            <div className="alert alert-error ask-error" role="alert">
              {error}
            </div>
          )}

          <form className="ask-composer" onSubmit={handleFormSubmit}>
            <div className="ask-input-wrap">
              <textarea
                aria-label="Nhập câu hỏi cho trợ lý"
                rows={2}
                maxLength={MAX_QUESTION_LEN}
                placeholder="Nhập câu hỏi của bạn (tối đa 500 ký tự, nhấn Enter để gửi)..."
                value={questionInput}
                onChange={(e) => setQuestionInput(e.target.value)}
                onKeyDown={handleKeyDown}
                readOnly={asking} // không dùng disabled: con trỏ sẽ mất khỏi ô sau mỗi câu hỏi
              />
              <span className="muted ask-char-count">
                {questionInput.length}/{MAX_QUESTION_LEN}
              </span>
            </div>

            <button
              type="submit"
              className="btn btn-primary ask-send-btn"
              disabled={asking || !questionInput.trim()}
            >
              {asking ? "Đang trả lời..." : "Gửi"}
            </button>
          </form>
        </section>

        <CitationPanel
          panelRef={panelRef}
          citations={activeCitations}
          selectedIndex={activeSource.index}
          onSelect={(idx) =>
            setActiveSource((prev) => ({ ...prev, index: idx }))
          }
          onClose={() =>
            setActiveSource((prev) => ({ ...prev, index: null }))
          }
        />
      </div>
    </div>
  );
}
