// Trang Hỏi trợ lý (RAG): lịch sử trò chuyện, câu trả lời hiện dần, nguồn [i] bấm được.
// Cuộc trò chuyện đang mở nằm trong địa chỉ (?c=12) nên tải lại trang vẫn còn; nội dung của nó nằm ở AskContext
// nên sang trang khác rồi quay lại cũng còn.
import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import * as api from "../api.js";
import { useAsk } from "../AskContext.jsx";
import ChatTurn from "../components/ChatTurn.jsx";
import CitationPanel from "../components/CitationPanel.jsx";
import ConversationList from "../components/ConversationList.jsx";
import LoadError, { canRetry } from "../components/LoadError.jsx";

const MAX_QUESTION_LEN = 500;
const NO_SOURCE = { turnKey: null, index: null };

export default function AskPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const openId = Number(searchParams.get("c")) || null;

  const {
    turns, conversationId, shownId, loading, asking, input, setInput, courseId, setCourseId,
    error, openError, history, historyError, reloadHistory, showConversation, submit, removeConversation,
  } = useAsk(); // prettier-ignore

  const [courses, setCourses] = useState([]);
  const [coursesError, setCoursesError] = useState("");
  const [suggestions, setSuggestions] = useState([]);
  const [source, setSource] = useState(NO_SOURCE);

  const lastOpenId = useRef(null);
  const threadRef = useRef(null);
  const inputRef = useRef(null);
  const panelRef = useRef(null);

  const [attempt, setAttempt] = useState(0); // tăng lên là tải lại lịch sử, học phần và gợi ý

  useEffect(() => {
    reloadHistory();
    api.listCourses().then(
      (list) => {
        setCourses(list);
        setCoursesError("");
      },
      (err) => setCoursesError(err.message)
    );
  }, [reloadHistory, attempt]);

  useEffect(() => {
    let active = true;
    // Gợi ý chỉ để tiện dùng: tải lỗi thì không hiện, không báo
    api.listSuggestions(courseId).then(
      (list) => active && setSuggestions(list),
      () => active && setSuggestions([])
    );
    return () => {
      active = false;
    };
  }, [courseId, attempt]);

  // Giữ địa chỉ và cuộc trò chuyện đang mở khớp nhau
  useEffect(() => {
    const addressChanged = openId !== lastOpenId.current;
    lastOpenId.current = openId;
    if (openId === shownId.current) return;
    if (addressChanged && openId !== null) {
      showConversation(openId);
    } else {
      // Quay lại từ trang khác (địa chỉ chưa có số), hoặc cuộc mới vừa được máy chủ cấp số
      setSearchParams(shownId.current === null ? {} : { c: String(shownId.current) }, { replace: true });
    }
  }, [openId, conversationId, shownId, showConversation, setSearchParams]);

  useEffect(() => setSource(NO_SOURCE), [openId]);

  // Luôn thấy phần mới nhất của hội thoại
  useEffect(() => {
    const thread = threadRef.current;
    if (thread && turns.length > 0) thread.scrollTop = thread.scrollHeight;
  }, [turns]);

  // Trên điện thoại khung nguồn nằm dưới hội thoại: cuộn tới để người dùng thấy nguồn vừa chọn.
  useEffect(() => {
    if (source.index !== null) {
      panelRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }, [source]);

  // Ô nhập cao dần theo nội dung (giới hạn trong CSS)
  useEffect(() => {
    const box = inputRef.current;
    box.style.height = "auto";
    box.style.height = `${box.scrollHeight}px`;
  }, [input]);

  function reload() {
    setAttempt((count) => count + 1);
    if (openError) showConversation(shownId.current);
  }

  function startNew() {
    showConversation(null);
    setSource(NO_SOURCE);
    if (openId !== null) setSearchParams({});
    inputRef.current?.focus();
  }

  function handleKeyDown(event) {
    // isComposing: Enter đang dùng để chốt chữ của bộ gõ tiếng Việt, chưa phải để gửi
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      submit(input);
    }
  }

  const courseCodes = Object.fromEntries(courses.map((course) => [course.id, course.code]));
  const sourceTurn = turns.find((turn) => turn.key === source.turnKey);
  const showSource = Boolean(sourceTurn) && source.index !== null;

  let note = "Trợ lý có thể sai, hãy đối chiếu với nguồn. Mỗi câu hỏi được trả lời riêng, hãy viết đủ ý.";
  if (turns.some((turn) => turn.pending)) {
    note = "Bạn có thể rời trang này, câu trả lời vẫn được lưu vào lịch sử.";
  } else if (asking) {
    note = "Trợ lý đang trả lời câu bạn hỏi ở cuộc trò chuyện khác, xong mới hỏi tiếp được.";
  }

  return (
    <div className="ask-page">
      <div className="page-header">
        <div>
          <h1>Hỏi trợ lý</h1>
          <p className="muted">
            Trả lời từ học liệu bạn được xem. Bấm số nguồn <code>[1]</code> để đối chiếu đoạn gốc.
          </p>
        </div>
      </div>

      <div className={`ask-layout ${showSource ? "with-source" : ""}`}>
        <ConversationList
          items={history}
          error={historyError}
          onRetry={reload}
          activeId={openId}
          onNew={startNew}
          onOpen={(id) => setSearchParams({ c: String(id) })}
          onDelete={removeConversation}
        />

        <section className="card ask-chat-card" aria-label="Hội thoại hỏi đáp">
          <div className="ask-thread" ref={threadRef}>
            {loading && <p className="muted">Đang mở cuộc trò chuyện...</p>}
            {!loading && !openError && turns.length === 0 && (
              <div className="ask-empty">
                <img src="/logo.webp" alt="" className="ask-empty-logo" />
                <h2>Bạn muốn hỏi gì về học liệu?</h2>
                {suggestions.length > 0 && (
                  <>
                    <p className="muted">Thử một câu có trong học liệu:</p>
                    <div className="ask-samples">
                      {suggestions.map((sample) => (
                        <button key={sample} type="button" className="ask-sample" disabled={asking} onClick={() => submit(sample)}>
                          {sample}
                        </button>
                      ))}
                    </div>
                  </>
                )}
              </div>
            )}
            {turns.map((turn) => (
              <ChatTurn
                key={turn.key}
                turn={turn}
                courseCode={courseCodes[turn.courseId]}
                activeIndex={source.turnKey === turn.key ? source.index : null}
                onSelectSource={(index) => setSource({ turnKey: turn.key, index })}
              />
            ))}
          </div>

          {(openError || coursesError) && (
            <div className="ask-error">
              <LoadError
                message={openError?.message || coursesError}
                onRetry={!openError || canRetry(openError) ? reload : undefined}
              />
            </div>
          )}
          {error && (
            <div className="alert alert-error ask-error" role="alert">
              {error}
            </div>
          )}

          <form
            className="ask-composer"
            onSubmit={(event) => {
              event.preventDefault();
              submit(input);
            }}
          >
            <textarea
              ref={inputRef}
              aria-label="Nhập câu hỏi cho trợ lý"
              rows={1}
              maxLength={MAX_QUESTION_LEN}
              placeholder="Nhập câu hỏi, Enter để gửi, Shift + Enter để xuống dòng"
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={handleKeyDown}
            />
            <div className="ask-composer-bar">
              <select
                className="ask-course-select"
                aria-label="Chọn học phần khi hỏi trợ lý"
                value={courseId}
                onChange={(event) => setCourseId(event.target.value)}
              >
                <option value="">Tất cả học phần</option>
                {courses.map((course) => (
                  <option key={course.id} value={course.id}>
                    {course.code} — {course.name}
                  </option>
                ))}
              </select>
              <span className="muted ask-char-count">
                {input.length}/{MAX_QUESTION_LEN}
              </span>
              <button
                type="submit"
                className="btn btn-primary btn-sm ask-send-btn"
                disabled={asking || loading || !input.trim()}
              >
                Gửi
              </button>
            </div>
          </form>
          <p className="muted ask-note">
            {note}
          </p>
        </section>

        {showSource && (
          <CitationPanel
            panelRef={panelRef}
            citations={sourceTurn.citations}
            selectedIndex={source.index}
            onSelect={(index) => setSource((prev) => ({ ...prev, index }))}
            onClose={() => setSource(NO_SOURCE)}
          />
        )}
      </div>
    </div>
  );
}
