// Trang Hỏi trợ lý (RAG): lịch sử trò chuyện, câu trả lời hiện dần, nguồn [i] bấm được.
// Cuộc trò chuyện đang mở nằm trong địa chỉ (?c=12) nên tải lại trang vẫn còn.
import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import * as api from "../api.js";
import ChatTurn from "../components/ChatTurn.jsx";
import CitationPanel from "../components/CitationPanel.jsx";
import ConversationList from "../components/ConversationList.jsx";

const MAX_QUESTION_LEN = 500;
const NO_SOURCE = { turnKey: null, index: null };

function toTurn({ id, question, course_id, answer, found, citations }) {
  return { key: `log-${id}`, question, courseId: course_id, text: answer, found, citations, pending: false };
}

export default function AskPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const openId = Number(searchParams.get("c")) || null;

  const [courses, setCourses] = useState([]);
  const [courseId, setCourseId] = useState("");
  const [suggestions, setSuggestions] = useState([]);
  const [history, setHistory] = useState(null);
  const [historyError, setHistoryError] = useState("");

  const [turns, setTurns] = useState([]);
  const [loading, setLoading] = useState(false);
  const [input, setInput] = useState("");
  const [error, setError] = useState("");
  const [source, setSource] = useState(NO_SOURCE);

  // Mỗi lần mở cuộc trò chuyện khác thì tăng `view`; kết quả về trễ của lần mở trước sẽ bị bỏ qua.
  const view = useRef(0);
  const shownId = useRef(null); // cuộc trò chuyện mà `turns` đang chứa
  const turnSeq = useRef(0);
  const leave = useRef(null); // huỷ mọi luồng đang nghe khi rời trang
  const threadRef = useRef(null);
  const inputRef = useRef(null);
  const panelRef = useRef(null);

  const asking = turns.some((turn) => turn.pending);

  const reloadHistory = useCallback(async () => {
    try {
      setHistory(await api.listConversations());
      setHistoryError("");
    } catch (err) {
      setHistoryError(err.message);
    }
  }, []);

  useEffect(() => {
    leave.current = new AbortController();
    const controller = leave.current;
    reloadHistory();
    api.listCourses().then(setCourses, (err) => setError(err.message));
    return () => controller.abort();
  }, [reloadHistory]);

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
  }, [courseId]);

  const showConversation = useCallback(async (id) => {
    const mine = ++view.current;
    shownId.current = id;
    setTurns([]);
    setError("");
    setSource(NO_SOURCE);
    setLoading(id !== null);
    if (id === null) return;
    try {
      const detail = await api.getConversation(id);
      if (mine === view.current) setTurns(detail.turns.map(toTurn));
    } catch (err) {
      if (mine === view.current) setError(err.message);
    } finally {
      if (mine === view.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (openId !== shownId.current) showConversation(openId);
  }, [openId, showConversation]);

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

  async function submit(rawText) {
    const question = rawText.trim();
    if (!question || asking || loading) return;

    const mine = view.current;
    const conversationId = shownId.current;
    const { signal } = leave.current;
    const scope = courseId ? Number(courseId) : null;
    const key = `new-${++turnSeq.current}`;
    const update = (changes) => {
      if (mine !== view.current) return;
      setTurns((prev) => prev.map((turn) => (turn.key === key ? { ...turn, ...changes } : turn)));
    };

    setError("");
    setInput("");
    setTurns((prev) => [
      ...prev,
      { key, question, courseId: scope, text: "", found: true, citations: [], pages: null, pending: true },
    ]);

    try {
      const done = await api.askStream(question, {
        course_id: scope,
        conversation_id: conversationId,
        signal,
        onEvent: (event) => update(event.type === "reading" ? { pages: event.pages } : { text: event.text }),
      });
      if (signal.aborted) return;
      const { text, found, citations } = done.answer;
      update({ text, found, citations, pending: false });
      if (mine === view.current) {
        if (done.conversation_id !== conversationId) {
          shownId.current = done.conversation_id; // đổi trước địa chỉ, để không tải lại thứ đang hiện
          setSearchParams(done.conversation_id ? { c: String(done.conversation_id) } : {}, { replace: true });
        }
      } else if (done.conversation_id === shownId.current) {
        // Người dùng đã sang chỗ khác rồi quay lại trước khi có câu trả lời
        showConversation(done.conversation_id);
      }
      reloadHistory();
    } catch (err) {
      if (signal.aborted || mine !== view.current) return;
      // Bỏ lượt hỏng và trả câu hỏi về ô nhập để gửi lại, trừ khi người dùng đã gõ câu khác
      setTurns((prev) => prev.filter((turn) => turn.key !== key));
      setInput((current) => current || question);
      setError(err.message);
    }
  }

  function startNew() {
    if (openId === null) showConversation(null);
    else setSearchParams({});
    inputRef.current?.focus();
  }

  async function removeConversation(id) {
    try {
      await api.deleteConversation(id);
      if (id === shownId.current) startNew();
      reloadHistory();
    } catch (err) {
      setHistoryError(err.message);
    }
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
          activeId={openId}
          onNew={startNew}
          onOpen={(id) => setSearchParams({ c: String(id) })}
          onDelete={removeConversation}
        />

        <section className="card ask-chat-card" aria-label="Hội thoại hỏi đáp">
          <div className="ask-thread" ref={threadRef}>
            {loading && <p className="muted">Đang mở cuộc trò chuyện...</p>}
            {!loading && turns.length === 0 && (
              <div className="ask-empty">
                <img src="/logo.webp" alt="" className="ask-empty-logo" />
                <h2>Bạn muốn hỏi gì về học liệu?</h2>
                {suggestions.length > 0 && (
                  <>
                    <p className="muted">Thử một câu có trong học liệu:</p>
                    <div className="ask-samples">
                      {suggestions.map((sample) => (
                        <button key={sample} type="button" className="ask-sample" onClick={() => submit(sample)}>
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
            {asking
              ? "Bạn có thể rời trang này, câu trả lời vẫn được lưu vào lịch sử."
              : "Trợ lý có thể sai, hãy đối chiếu với nguồn. Mỗi câu hỏi được trả lời riêng, hãy viết đủ ý."}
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
