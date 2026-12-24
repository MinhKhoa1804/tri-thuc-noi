// Một bộ ôn tập: lật thẻ, làm trắc nghiệm; người tạo có thêm mục duyệt thẻ và công bố.
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import * as api from "../api.js";
import { StudyStatus } from "./StudyPage.jsx";

const POLL_MS = 4000;

function SourceLink({ set, pageNo }) {
  // Mở tab mới để không mất tiến độ đang ôn
  return (
    <a className="study-source" href={`/read/${set.version_id}/${pageNo}`} target="_blank" rel="noreferrer">
      Xem trang {pageNo} trong tài liệu
    </a>
  );
}

function Flashcards({ set }) {
  // Hàng đợi vị trí thẻ: "Chưa thuộc" thì đưa xuống cuối, "Đã thuộc" thì bỏ ra
  const [queue, setQueue] = useState(() => set.cards.map((_, index) => index));
  const [flipped, setFlipped] = useState(false);

  if (queue.length === 0) {
    return (
      <section className="card state-card">
        <h2>Bạn đã thuộc cả {set.cards.length} thẻ</h2>
        <button type="button" className="btn btn-primary" onClick={() => setQueue(set.cards.map((_, i) => i))}>
          Ôn lại từ đầu
        </button>
      </section>
    );
  }

  const card = set.cards[queue[0]];
  function answer(known) {
    setFlipped(false);
    setQueue(([first, ...rest]) => (known ? rest : [...rest, first]));
  }

  return (
    <section className="study-stage" aria-label="Thẻ ghi nhớ">
      <p className="muted" role="status">
        Đã thuộc {set.cards.length - queue.length}/{set.cards.length} thẻ
      </p>
      <button type="button" className="card flashcard" onClick={() => setFlipped((value) => !value)}>
        <span className="muted">{flipped ? "Mô tả" : "Khái niệm"}</span>
        <span className={flipped ? "flashcard-back" : "flashcard-front"} aria-live="polite">
          {flipped ? card.description : card.term}
        </span>
        <span className="muted">{flipped ? "Bấm để xem lại khái niệm" : "Tự nhớ lại, rồi bấm để xem mô tả"}</span>
      </button>
      {flipped && (
        <div className="study-actions">
          <button type="button" className="btn btn-secondary" onClick={() => answer(false)}>
            Chưa thuộc
          </button>
          <button type="button" className="btn btn-primary" onClick={() => answer(true)}>
            Đã thuộc
          </button>
          <SourceLink set={set} pageNo={card.page_no} />
        </div>
      )}
    </section>
  );
}

function Quiz({ set }) {
  const [answers, setAnswers] = useState([]); // lựa chọn của từng câu đã làm
  const [chosen, setChosen] = useState(null);
  const total = set.quiz.length;

  if (total === 0) {
    return (
      <section className="card state-card">
        <p className="muted">Bộ này có quá ít thẻ để ghép câu trắc nghiệm (cần ít nhất 4 thẻ khác chủ đề nhau).</p>
      </section>
    );
  }

  if (answers.length === total) {
    const wrong = set.quiz.filter((question, i) => answers[i] !== question.correct);
    return (
      <section className="card study-result">
        <h2 role="status">
          Bạn đúng {total - wrong.length}/{total} câu
        </h2>
        {wrong.length > 0 && (
          <>
            <p className="muted">Nên xem lại:</p>
            <ul>
              {wrong.map((question) => (
                <li key={question.card_id}>
                  {question.text} <strong>{question.options[question.correct]}</strong>.{" "}
                  <SourceLink set={set} pageNo={question.page_no} />
                </li>
              ))}
            </ul>
          </>
        )}
        <button type="button" className="btn btn-primary" onClick={() => setAnswers([])}>
          Làm lại
        </button>
      </section>
    );
  }

  const question = set.quiz[answers.length];
  const done = chosen !== null;
  return (
    <section className="card study-question" aria-label="Câu trắc nghiệm">
      <p className="muted">
        Câu {answers.length + 1}/{total}
      </p>
      <h2>{question.text}</h2>
      <div className="study-options">
        {question.options.map((option, index) => {
          let state = "";
          if (done && index === question.correct) state = "right";
          else if (done && index === chosen) state = "wrong";
          return (
            <button
              key={option}
              type="button"
              className={`study-option ${state}`}
              disabled={done}
              onClick={() => setChosen(index)}
            >
              <span>{String.fromCharCode(65 + index)}.</span> {option}
              {state === "right" && <strong> ✓ Đáp án đúng</strong>}
              {state === "wrong" && <strong> ✗ Bạn chọn</strong>}
            </button>
          );
        })}
      </div>
      {done && (
        <div className="study-actions">
          <span role="status">{chosen === question.correct ? "Chính xác." : "Chưa đúng."}</span>
          <SourceLink set={set} pageNo={question.page_no} />
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => {
              setAnswers((list) => [...list, chosen]);
              setChosen(null);
            }}
          >
            {answers.length + 1 === total ? "Xem kết quả" : "Câu tiếp theo"}
          </button>
        </div>
      )}
    </section>
  );
}

/** Nút xoá hai bước: bấm lần đầu để hỏi lại, bấm lần nữa mới xoá. */
function DeleteButton({ label, disabled, onDelete }) {
  const [asking, setAsking] = useState(false);
  if (!asking) {
    return (
      <button type="button" className="btn btn-secondary btn-sm" disabled={disabled} onClick={() => setAsking(true)}>
        {label}
      </button>
    );
  }
  return (
    <span className="study-confirm">
      <button type="button" className="btn btn-danger btn-sm" disabled={disabled} onClick={onDelete}>
        Xoá hẳn
      </button>
      <button type="button" className="btn btn-secondary btn-sm" onClick={() => setAsking(false)}>
        Thôi
      </button>
    </span>
  );
}

function Manage({ set, busy, onDeleteCard, onDeleteSet }) {
  return (
    <section className="card study-manage" aria-label="Duyệt thẻ">
      <p className="muted">
        Thẻ do mô hình AI rút ra nên có thể sai. Hãy đối chiếu với trang nguồn và xoá thẻ không đạt; câu trắc
        nghiệm sẽ tự ghép lại từ các thẻ còn lại.
      </p>
      <ul>
        {set.cards.map((card) => (
          <li key={card.id}>
            <div>
              <strong>{card.term}</strong>
              <p>{card.description}</p>
              <SourceLink set={set} pageNo={card.page_no} />
            </div>
            <DeleteButton label="Xoá thẻ" disabled={busy} onDelete={() => onDeleteCard(card.id)} />
          </li>
        ))}
      </ul>
      <DeleteButton label="Xoá cả bộ" disabled={busy} onDelete={onDeleteSet} />
    </section>
  );
}

const TABS = [
  { id: "cards", label: "Thẻ ghi nhớ" },
  { id: "quiz", label: "Trắc nghiệm" },
  { id: "manage", label: "Duyệt thẻ", manage: true },
];

export default function StudySetPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [set, setSet] = useState(null);
  const [tab, setTab] = useState("cards");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      setSet(await api.getStudySet(id));
      setError("");
    } catch (err) {
      setError(err.message || "Không tải được bộ ôn tập.");
    }
  }, [id]);

  useEffect(() => {
    setSet(null);
    setTab("cards");
    load();
  }, [load]);

  const pending = set?.status === "pending";
  useEffect(() => {
    if (!pending) return undefined;
    const timer = setInterval(load, POLL_MS);
    return () => clearInterval(timer);
  }, [pending, load]);

  async function act(action) {
    setBusy(true);
    try {
      await action();
      setError("");
    } catch (err) {
      setError(err.message || "Không thực hiện được.");
    } finally {
      setBusy(false);
    }
  }

  // Thẻ đổi (xoá bớt, sinh thêm) thì lượt ôn đang dở không còn đúng, nên bắt đầu lại
  const cardsKey = set?.cards.map((card) => card.id).join("-");

  return (
    <div className="study-page">
      <div className="breadcrumb">
        <Link to="/study" className="breadcrumb-link">
          ← Tất cả bộ ôn tập
        </Link>
      </div>

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}
      {!set && !error && <p className="muted">Đang tải...</p>}

      {set && (
        <>
          <div className="page-header">
            <div>
              <h1>{set.title}</h1>
              <p className="muted">
                {set.document_title}, trang {set.page_from}–{set.page_to}
              </p>
            </div>
            {set.can_manage && (
              <div className="study-publish">
                <StudyStatus set={set} />
                {set.status === "ready" && (
                  <button
                    type="button"
                    className={set.published ? "btn btn-secondary" : "btn btn-primary"}
                    disabled={busy || set.cards.length === 0}
                    onClick={() =>
                      act(async () => setSet(await api.updateStudySet(set.id, { published: !set.published })))
                    }
                  >
                    {set.published ? "Ngừng công bố" : "Công bố cho học viên"}
                  </button>
                )}
              </div>
            )}
          </div>

          {set.error && set.can_manage && <div className="alert alert-info">{set.error}</div>}

          {pending ? (
            <section className="card state-card" role="status">
              <h2>
                Đang sinh thẻ: {set.card_count}/{set.target}
              </h2>
              <p className="muted">Mỗi đoạn mất khoảng nửa phút. Trang này tự cập nhật, bạn có thể quay lại sau.</p>
            </section>
          ) : (
            <div className="study-tabs" role="group" aria-label="Cách ôn">
              {TABS.filter((item) => !item.manage || set.can_manage).map((item) => (
                <button key={item.id} type="button" aria-pressed={tab === item.id} onClick={() => setTab(item.id)}>
                  {item.label}
                </button>
              ))}
            </div>
          )}

          {!pending && tab !== "manage" && set.cards.length === 0 && (
            <section className="card state-card">
              <p className="muted">Bộ này không có thẻ nào.</p>
            </section>
          )}
          {!pending && tab === "cards" && set.cards.length > 0 && <Flashcards key={cardsKey} set={set} />}
          {!pending && tab === "quiz" && set.cards.length > 0 && <Quiz key={cardsKey} set={set} />}
          {((!pending && tab === "manage") || (pending && set.can_manage)) && (
            <Manage
              set={set}
              busy={busy}
              onDeleteCard={(cardId) =>
                act(async () => {
                  await api.deleteStudyCard(set.id, cardId);
                  await load();
                })
              }
              onDeleteSet={() =>
                act(async () => {
                  await api.deleteStudySet(set.id);
                  navigate("/study", { replace: true });
                })
              }
            />
          )}
        </>
      )}
    </div>
  );
}
