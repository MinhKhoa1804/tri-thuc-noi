// Cuộc trò chuyện đang mở với trợ lý. Đặt ngoài các trang để sang trang khác rồi quay lại vẫn còn nguyên,
// kể cả khi trợ lý đang trả lời dở. Đăng xuất hoặc tải lại trang thì mất, nhưng lịch sử vẫn nằm trên máy chủ.
import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import * as api from "./api.js";

const AskContext = createContext(null);

function toTurn({ id, question, course_id, answer, found, citations }) {
  return { key: `log-${id}`, question, courseId: course_id, text: answer, found, citations, pending: false };
}

export function AskProvider({ children }) {
  const [turns, setTurns] = useState([]);
  const [conversationId, setConversationId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [asking, setAsking] = useState(false); // mỗi người chỉ có một câu đang chờ, ở bất kỳ cuộc trò chuyện nào
  const [input, setInput] = useState("");
  const [courseId, setCourseId] = useState("");
  const [error, setError] = useState(""); // gửi câu hỏi không được
  const [openError, setOpenError] = useState(null); // mở cuộc trò chuyện cũ không được
  const [history, setHistory] = useState(null);
  const [historyError, setHistoryError] = useState("");

  // Mỗi lần mở cuộc trò chuyện khác thì tăng `view`; kết quả về trễ của lần mở trước sẽ bị bỏ qua.
  const view = useRef(0);
  const shownId = useRef(null); // luôn bằng conversationId, nhưng đọc được ngay không cần chờ vẽ lại
  const turnSeq = useRef(0);
  const leave = useRef(null); // huỷ mọi luồng đang nghe khi đăng xuất

  useEffect(() => {
    leave.current = new AbortController();
    const controller = leave.current;
    return () => controller.abort();
  }, []);

  const setShown = useCallback((id) => {
    shownId.current = id;
    setConversationId(id);
  }, []);

  const reloadHistory = useCallback(async () => {
    try {
      setHistory(await api.listConversations());
      setHistoryError("");
    } catch (err) {
      setHistoryError(err.message);
    }
  }, []);

  /** Mở một cuộc trò chuyện; id là null thì mở cuộc mới, còn trống. */
  const showConversation = useCallback(
    async (id) => {
      const mine = ++view.current;
      setShown(id);
      setTurns([]);
      setError("");
      setOpenError(null);
      setLoading(id !== null);
      if (id === null) return;
      try {
        const detail = await api.getConversation(id);
        if (mine === view.current) setTurns(detail.turns.map(toTurn));
      } catch (err) {
        if (mine === view.current) setOpenError(err);
      } finally {
        if (mine === view.current) setLoading(false);
      }
    },
    [setShown]
  );

  async function submit(rawText) {
    const question = rawText.trim();
    if (!question || asking || loading) return;

    const mine = view.current;
    const askedIn = shownId.current;
    const { signal } = leave.current;
    const scope = courseId ? Number(courseId) : null;
    const key = `new-${++turnSeq.current}`;
    const update = (changes) => {
      if (mine !== view.current) return;
      setTurns((prev) => prev.map((turn) => (turn.key === key ? { ...turn, ...changes } : turn)));
    };

    setAsking(true);
    setError("");
    setOpenError(null);
    setInput("");
    setTurns((prev) => [
      ...prev,
      { key, question, courseId: scope, text: "", found: true, citations: [], pages: null, pending: true },
    ]);

    try {
      const done = await api.askStream(question, {
        course_id: scope,
        conversation_id: askedIn,
        signal,
        onEvent: (event) => update(event.type === "reading" ? { pages: event.pages } : { text: event.text }),
      });
      if (signal.aborted) return;
      const { text, found, citations } = done.answer;
      update({ text, found, citations, pending: false });
      if (mine === view.current) {
        setShown(done.conversation_id);
      } else if (done.conversation_id !== null && done.conversation_id === shownId.current) {
        // Người dùng đã mở cuộc khác rồi quay lại trước khi có câu trả lời
        showConversation(done.conversation_id);
      }
      reloadHistory();
    } catch (err) {
      if (signal.aborted || mine !== view.current) return;
      // Bỏ lượt hỏng và trả câu hỏi về ô nhập để gửi lại, trừ khi người dùng đã gõ câu khác
      setTurns((prev) => prev.filter((turn) => turn.key !== key));
      setInput((current) => current || question);
      setError(err.message);
    } finally {
      setAsking(false);
    }
  }

  async function removeConversation(id) {
    try {
      await api.deleteConversation(id);
      if (id === shownId.current) showConversation(null);
      reloadHistory();
    } catch (err) {
      setHistoryError(err.message);
    }
  }

  const value = {
    turns, conversationId, shownId, loading, asking, input, setInput, courseId, setCourseId,
    error, openError, history, historyError, reloadHistory, showConversation, submit, removeConversation,
  }; // prettier-ignore
  return <AskContext.Provider value={value}>{children}</AskContext.Provider>;
}

export function useAsk() {
  return useContext(AskContext);
}
