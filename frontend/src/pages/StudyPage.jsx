// Trang Ôn tập: danh sách bộ thẻ. Giảng viên tạo bộ mới từ một chương hoặc khoảng trang của tài liệu.
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { hasRole, useAuth } from "../AuthContext.jsx";
import * as api from "../api.js";
import { watchStudySet } from "../components/StudyNotifier.jsx";

const POLL_MS = 4000;

export function StudyStatus({ set }) {
  if (set.status === "pending") {
    const progress = set.card_count === 0 ? "Đang viết tóm tắt" : `Đang sinh ${set.card_count}/${set.target} thẻ`;
    return <span className="badge badge-warn">{progress}</span>;
  }
  if (set.status === "failed") return <span className="badge badge-warn">Không sinh được</span>;
  if (!set.published) return <span className="badge badge-neutral">Chờ duyệt</span>;
  return <span className="badge badge-accent">Đã công bố</span>;
}

function CreateForm({ onCreated }) {
  const [documents, setDocuments] = useState([]);
  const [documentId, setDocumentId] = useState("");
  const [outline, setOutline] = useState(null);
  const [chapter, setChapter] = useState(""); // vị trí trong outline.chapters; "" là tự nhập khoảng trang
  const [title, setTitle] = useState("");
  const [pageFrom, setPageFrom] = useState("1");
  const [pageTo, setPageTo] = useState("");
  const [target, setTarget] = useState("12");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api
      .listDocuments()
      .then((list) => active && setDocuments(list))
      .catch((err) => active && setError(err.message));
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    setOutline(null);
    setError("");
    if (!documentId) return undefined;
    let active = true;
    api
      .getStudyOutline(documentId)
      .then((data) => {
        if (!active) return;
        setOutline(data);
        if (data.chapters.length > 0) {
          chooseChapter("0", data);
        } else {
          chooseChapter("", data);
        }
      })
      .catch((err) => active && setError(err.message));
    return () => {
      active = false;
    };
    // chooseChapter chỉ đặt lại các ô nhập, không cần theo dõi
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [documentId]);

  function chooseChapter(value, data = outline) {
    setChapter(value);
    const picked = value === "" ? null : data.chapters[Number(value)];
    const name = documents.find((d) => String(d.id) === String(documentId))?.title || "";
    setTitle((picked ? picked.title : name).slice(0, 255));
    setPageFrom(String(picked ? picked.page_from : 1));
    setPageTo(String(picked ? picked.page_to : data.total_pages));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const created = await api.createStudySet({
        document_id: Number(documentId),
        title: title.trim(),
        page_from: Number(pageFrom),
        page_to: Number(pageTo),
        target: Number(target),
      });
      onCreated(created);
    } catch (err) {
      setError(err.message || "Không tạo được bộ ôn tập.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="card study-form stack-form" onSubmit={handleSubmit}>
      <div className="form-grid-2">
        <div className="form-group">
          <label htmlFor="study-document">Tài liệu *</label>
          <select
            id="study-document"
            value={documentId}
            onChange={(e) => setDocumentId(e.target.value)}
            required
          >
            <option value="">Chọn tài liệu</option>
            {documents.map((doc) => (
              <option key={doc.id} value={doc.id}>
                {doc.title}
              </option>
            ))}
          </select>
        </div>
        <div className="form-group">
          <label htmlFor="study-chapter">Chương</label>
          <select
            id="study-chapter"
            value={chapter}
            onChange={(e) => chooseChapter(e.target.value)}
            disabled={!outline}
          >
            {(outline?.chapters || []).map((item, index) => (
              <option key={`${item.page_from}-${item.title}`} value={index}>
                {item.title} (trang {item.page_from}–{item.page_to})
              </option>
            ))}
            <option value="">Tự chọn khoảng trang</option>
          </select>
        </div>
      </div>

      {outline && (
        <>
          <div className="form-group">
            <label htmlFor="study-title">Tên bộ ôn tập *</label>
            <input
              id="study-title"
              type="text"
              maxLength={255}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
            />
          </div>
          <div className="study-form-row">
            <div className="form-group">
              <label htmlFor="study-from">Từ trang</label>
              <input
                id="study-from"
                type="number"
                min={1}
                max={outline.total_pages}
                value={pageFrom}
                onChange={(e) => setPageFrom(e.target.value)}
                required
              />
            </div>
            <div className="form-group">
              <label htmlFor="study-to">Đến trang</label>
              <input
                id="study-to"
                type="number"
                min={1}
                max={outline.total_pages}
                value={pageTo}
                onChange={(e) => setPageTo(e.target.value)}
                required
              />
            </div>
            <div className="form-group">
              <label htmlFor="study-target">Số thẻ (4–30)</label>
              <input
                id="study-target"
                type="number"
                min={4}
                max={30}
                value={target}
                onChange={(e) => setTarget(e.target.value)}
                required
              />
            </div>
          </div>
          <p className="muted field-hint">
            Mỗi bộ gồm bản tóm tắt, thẻ ghi nhớ và câu trắc nghiệm. Mô hình chạy ngay trên máy chủ nên một bộ
            mất vài phút. Bạn có thể sang trang khác, khi xong sẽ có thông báo.
          </p>
        </>
      )}
      {documentId && !outline && !error && <p className="muted">Đang đọc các chương...</p>}

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}
      <div className="form-actions">
        <button type="submit" className="btn btn-primary" disabled={!outline || submitting}>
          {submitting ? "Đang gửi..." : "Sinh bộ ôn tập"}
        </button>
      </div>
    </form>
  );
}

export default function StudyPage() {
  const { user } = useAuth();
  const isStaff = hasRole(user, ["lecturer", "admin"]);
  const [sets, setSets] = useState(null);
  const [error, setError] = useState("");
  const [creating, setCreating] = useState(false);

  const load = useCallback(async () => {
    try {
      setSets(await api.listStudySets());
      setError("");
    } catch (err) {
      setError(err.message || "Không tải được danh sách bộ ôn tập.");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // Còn bộ đang sinh thì tự cập nhật tiến độ
  const generating = Boolean(sets?.some((set) => set.status === "pending"));
  useEffect(() => {
    if (!generating) return undefined;
    const timer = setInterval(load, POLL_MS);
    return () => clearInterval(timer);
  }, [generating, load]);

  return (
    <div className="study-page">
      <div className="page-header">
        <div>
          <h1>Ôn tập</h1>
          <p className="muted">Tóm tắt chương, thẻ ghi nhớ và câu trắc nghiệm rút ra từ chính học liệu, kèm số trang để xem lại.</p>
        </div>
        {isStaff && (
          <button
            type="button"
            className={creating ? "btn btn-secondary" : "btn btn-primary"}
            aria-expanded={creating}
            onClick={() => setCreating((open) => !open)}
          >
            {creating ? "Đóng" : "Tạo bộ ôn tập"}
          </button>
        )}
      </div>

      {creating && (
        <CreateForm
          onCreated={(created) => {
            watchStudySet(user.id, created);
            setCreating(false);
            load();
          }}
        />
      )}

      {error && (
        <div className="alert alert-error" role="alert">
          {error}{" "}
          <button type="button" className="btn btn-secondary btn-sm" onClick={load}>
            Thử lại
          </button>
        </div>
      )}
      {!sets && !error && <p className="muted">Đang tải...</p>}

      {sets?.length === 0 && (
        <section className="card state-card">
          <h2>Chưa có bộ ôn tập nào</h2>
          <p className="muted">
            {isStaff
              ? "Bấm “Tạo bộ ôn tập”, chọn tài liệu và chương để bắt đầu."
              : "Khi giảng viên công bố bộ ôn tập cho học liệu của bạn, nó sẽ hiện ở đây."}
          </p>
        </section>
      )}

      {sets?.length > 0 && (
        <ul className="study-list">
          {sets.map((set) => (
            <li key={set.id}>
              <Link to={`/study/${set.id}`} className="card study-item">
                <span className="study-item-title">{set.title}</span>
                <span className="muted">{set.document_title}</span>
                <span className="study-item-meta">
                  <span className="muted">
                    {set.card_count} thẻ · trang {set.page_from}–{set.page_to}
                  </span>
                  {set.can_manage && <StudyStatus set={set} />}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
