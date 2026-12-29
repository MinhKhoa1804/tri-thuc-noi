// Trang đọc nội dung một trang tài liệu (/read/:versionId/:pageNo).
// Mặc định hiện ảnh trang giống bản gốc; có thể chuyển sang văn bản đã trích xuất để sao chép.
// Tài liệu không có ảnh trang (máy chủ không có Word, hoặc dữ liệu giả) thì chỉ hiện văn bản.
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import * as api from "../api.js";
import { useAuth } from "../AuthContext.jsx";
import { libraryPath, saveProgress } from "../progress.js";

// Ảnh của một trang. Tải sẵn trang sau để bấm "Trang sau" là thấy ngay.
function usePageImage(versionId, pageNo, totalPages, enabled) {
  const [image, setImage] = useState({ key: "", url: "", failed: false });
  const cache = useRef(new Map()); // "phiên bản/trang" -> Promise<địa chỉ blob>

  const fetchImage = useCallback((key) => {
    const urls = cache.current;
    if (!urls.has(key)) {
      const [verId, no] = key.split("/");
      const pending = api.getPageImage(verId, no).then((blob) => URL.createObjectURL(blob));
      pending.catch(() => urls.delete(key)); // lỗi thì lần sau được tải lại
      urls.set(key, pending);
    }
    return urls.get(key);
  }, []);

  const key = `${versionId}/${pageNo}`;
  useEffect(() => {
    if (!enabled) return undefined;
    let active = true;
    fetchImage(key)
      .then((url) => {
        if (!active) return;
        setImage({ key, url, failed: false });
        // Chỉ giữ vài trang gần nhất, tránh tốn bộ nhớ khi đọc giáo trình dài
        for (const old of [...cache.current.keys()].slice(0, -4)) {
          if (old === key) continue;
          cache.current.get(old).then((u) => URL.revokeObjectURL(u)).catch(() => {});
          cache.current.delete(old);
        }
        if (pageNo < totalPages) fetchImage(`${versionId}/${pageNo + 1}`).catch(() => {});
      })
      .catch(() => {
        if (active) setImage({ key, url: "", failed: true });
      });
    return () => {
      active = false;
    };
  }, [key, versionId, pageNo, totalPages, enabled, fetchImage]);

  useEffect(() => {
    const urls = cache.current;
    return () => {
      for (const pending of urls.values()) {
        pending.then((url) => URL.revokeObjectURL(url)).catch(() => {});
      }
      urls.clear();
    };
  }, []);

  return { url: image.url, failed: image.failed && image.key === key, current: image.key === key };
}

const SWIPE_MIN = 60; // điểm ảnh; ngắn hơn thì coi là chạm nhầm

/** Vuốt ngang trên màn hình cảm ứng: gọi onSwipe(1) khi vuốt sang trái (trang sau), onSwipe(-1) khi vuốt sang phải. */
function useSwipe(onSwipe) {
  const start = useRef(null);
  return {
    onTouchStart(event) {
      const touch = event.touches[0];
      // Hai ngón hoặc đang phóng to là xem kỹ trang; sát mép màn hình là cử chỉ Lùi của điện thoại
      const zoomed = window.visualViewport?.scale > 1.05;
      const atEdge = touch.clientX < 24 || touch.clientX > window.innerWidth - 24;
      start.current = event.touches.length > 1 || zoomed || atEdge ? null : { x: touch.clientX, y: touch.clientY };
    },
    onTouchEnd(event) {
      const from = start.current;
      start.current = null;
      if (!from || window.getSelection()?.toString()) return; // đang bôi chọn chữ thì không lật
      const dx = event.changedTouches[0].clientX - from.x;
      const dy = event.changedTouches[0].clientY - from.y;
      if (Math.abs(dx) >= SWIPE_MIN && Math.abs(dx) > 2 * Math.abs(dy)) onSwipe(dx < 0 ? 1 : -1);
    },
  };
}

export default function ReaderPage() {
  const { versionId, pageNo } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [page, setPage] = useState(null);
  const [docTitle, setDocTitle] = useState("");
  const [jumpInput, setJumpInput] = useState(String(pageNo || 1));
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [errorStatus, setErrorStatus] = useState(null);
  const [showText, setShowText] = useState(false);

  // Đánh số lượt gọi để khi bấm chuyển trang nhanh chỉ hiển thị trang bấm sau cùng.
  const latestFetch = useRef(0);
  const lastVersionRef = useRef(null);
  const knownDocIdRef = useRef(null);
  const turnedRef = useRef(false); // đã tự lật trang; mở một trang từ Tìm kiếm rồi đóng thì không tính là đọc dở

  const loadPage = useCallback(async (verId, targetPageNo) => {
    const turn = ++latestFetch.current;
    const isSameVersion = lastVersionRef.current === String(verId);

    setLoading(true);
    setError("");
    setErrorStatus(null);
    if (!isSameVersion) {
      setPage(null);
      setDocTitle("");
      knownDocIdRef.current = null;
    }

    try {
      const data = await api.getPage(verId, targetPageNo);
      if (turn !== latestFetch.current) return;

      lastVersionRef.current = String(verId);
      knownDocIdRef.current = data.document_id;
      setPage(data);
      setJumpInput(String(data.page_no));

    } catch (err) {
      if (turn !== latestFetch.current) return;
      setError(err.message || "Không thể tải nội dung trang tài liệu.");
      setErrorStatus(err.status ?? null);
      if (!isSameVersion || err.status === 404) {
        setPage(null);
      }
    } finally {
      if (turn === latestFetch.current) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    loadPage(versionId, pageNo);
  }, [versionId, pageNo, loadPage]);

  // Lấy tên theo tài liệu, tách khỏi việc tải trang: lật trang nhanh không làm mất tên.
  const documentId = page?.document_id;
  useEffect(() => {
    if (!documentId) return undefined;
    let active = true;
    api
      .getDocument(documentId)
      .then((doc) => {
        if (active) setDocTitle(doc?.title || "");
      })
      .catch(() => {
        // Không chặn việc đọc trang nếu lỗi phụ khi lấy tiêu đề tài liệu.
      });
    return () => {
      active = false;
    };
  }, [documentId]);

  useEffect(() => {
    setJumpInput(String(pageNo || 1));
  }, [pageNo]);

  function goToPage(nextPage) {
    const total = page?.total_pages;
    if (!Number.isInteger(nextPage) || nextPage < 1) return;
    if (total && nextPage > total) return;
    if (String(nextPage) === String(pageNo)) return;
    turnedRef.current = true;
    navigate(`/read/${versionId}/${nextPage}`);
  }

  function handleJumpSubmit(event) {
    event.preventDefault();
    const num = Number(jumpInput.trim());
    if (!Number.isInteger(num) || num < 1) return;
    const clamped = page?.total_pages
      ? Math.min(page.total_pages, num)
      : num;
    goToPage(clamped);
  }

  function handleJumpKeyDown(event) {
    if (event.key === "Enter" && event.nativeEvent.isComposing) {
      event.preventDefault();
    }
  }

  const backToDocId = page?.document_id || knownDocIdRef.current;
  const backUrl = backToDocId ? `/documents/${backToDocId}` : libraryPath();
  const backLabel = backToDocId ? "← Quay lại tài liệu" : "← Quay lại Thư viện";

  const currentPageNo = page?.page_no ?? Number(pageNo);
  const totalPages = page?.total_pages ?? 0;
  // Trang đang mở theo địa chỉ, có thể chưa tải xong: bấm "Trang sau" hai lần liền thì sang đúng hai trang
  const openPageNo = Number(pageNo);

  // Nhớ trang đang đọc để lần sau đọc tiếp. Về trang đầu hoặc tới trang cuối thì không còn gì dở dang
  useEffect(() => {
    if (!page || !turnedRef.current) return;
    const unfinished = page.page_no > 1 && page.page_no < page.total_pages;
    saveProgress("reading", user.id, page.document_id, unfinished ? { version_id: page.version_id, page: page.page_no } : null);
  }, [page, user.id]);

  const swipe = useSwipe((step) => goToPage(openPageNo + step));

  useEffect(() => {
    function handleKey(event) {
      const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
      // Alt + mũi tên là Lùi/Tới của trình duyệt; trong ô nhập thì mũi tên dùng để di chuyển con trỏ
      if (!step || event.repeat || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
      if (event.target.closest?.("input, textarea, select, [role=dialog]")) return;
      event.preventDefault();
      goToPage(openPageNo + step);
    }
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  });

  // Ảnh lỗi thì tự chuyển sang văn bản, người đọc không bị kẹt
  const image = usePageImage(
    page?.version_id,
    page?.page_no,
    totalPages,
    Boolean(page?.has_image) && !showText,
  );
  const imageMode = Boolean(page?.has_image) && !showText && !image.failed;

  // Sang trang khác thì đọc từ đầu trang
  const shownPage = page ? `${page.version_id}/${page.page_no}` : "";
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [shownPage]);

  return (
    <div className="reader-page">
      <div className="reader-topbar">
        <div className="breadcrumb">
          <Link to={backUrl} className="breadcrumb-link">
            {backLabel}
          </Link>
        </div>

        {docTitle && <span className="reader-doc-title muted">{docTitle}</span>}
      </div>

      {error && (
        <section className="card state-card" role="alert">
          <h2>
            {errorStatus === 404
              ? "Không thể mở trang tài liệu"
              : "Không tải được nội dung trang"}
          </h2>
          <p className="muted">{error}</p>
          <div className="reader-error-actions">
            {errorStatus !== 404 && (
              <button
                type="button"
                className="btn btn-primary"
                onClick={() => loadPage(versionId, pageNo)}
              >
                Thử lại
              </button>
            )}
            <Link to={backUrl} className="btn btn-secondary">
              {backToDocId ? "Quay lại tài liệu" : "Quay lại Thư viện"}
            </Link>
          </div>
        </section>
      )}

      {!error && !page && loading && (
        <section className="card state-card">
          <p className="muted">Đang tải nội dung trang {pageNo}...</p>
        </section>
      )}

      {!error && page && (
        <>
          <section className="card reader-toolbar" aria-label="Điều hướng trang">
            <div className="reader-page-info">
              <h1>
                Trang {currentPageNo} / {totalPages}
              </h1>
              {page.from_ocr && (
                <span className="badge badge-accent">
                  Nhận dạng từ ảnh (OCR)
                </span>
              )}
              {loading && (
                <span className="muted reader-loading-tag">Đang tải...</span>
              )}
            </div>

            {page.has_image && (
              <div className="reader-mode" role="group" aria-label="Cách hiển thị trang">
                <button type="button" aria-pressed={!showText} onClick={() => setShowText(false)}>
                  Trang gốc
                </button>
                <button type="button" aria-pressed={showText} onClick={() => setShowText(true)}>
                  Văn bản
                </button>
              </div>
            )}

            <div className="reader-nav-controls">
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => goToPage(openPageNo - 1)}
                disabled={openPageNo <= 1}
              >
                ← Trang trước
              </button>

              <form className="reader-jump-form" onSubmit={handleJumpSubmit}>
                <label htmlFor="reader-jump-input" className="muted">
                  Tới trang
                </label>
                <input
                  id="reader-jump-input"
                  type="number"
                  min={1}
                  max={totalPages || undefined}
                  value={jumpInput}
                  onChange={(e) => setJumpInput(e.target.value)}
                  onKeyDown={handleJumpKeyDown}
                />
                <button type="submit" className="btn btn-secondary btn-sm">
                  Đi
                </button>
              </form>

              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => goToPage(openPageNo + 1)}
                disabled={totalPages > 0 && openPageNo >= totalPages}
              >
                Trang sau →
              </button>
            </div>
          </section>

          {image.failed && !showText && page.has_image && (
            <p className="muted" role="status">
              Không tải được ảnh trang, đang hiện phần văn bản.
            </p>
          )}

          <p className="muted reader-hint">Lật trang bằng phím ← → hoặc vuốt ngang.</p>

          {imageMode ? (
            <article
              {...swipe}
              className={`reader-sheet ${loading || !image.current ? "reader-loading" : ""}`}
              aria-busy={loading || !image.current}
            >
              {image.url ? (
                <img
                  src={image.url}
                  alt={`Trang ${currentPageNo}${docTitle ? ` của ${docTitle}` : ""}. Chọn "Văn bản" để đọc chữ.`}
                />
              ) : (
                <p className="muted">Đang tải trang...</p>
              )}
            </article>
          ) : (
            <article
              {...swipe}
              className={`card reader-content-card ${loading ? "reader-loading" : ""}`}
              aria-busy={loading}
            >
              {page.text.trim() ? (
                <div className="reader-text">{page.text}</div>
              ) : (
                <p className="muted">Trang này không có chữ (trang trắng hoặc chỉ có hình).</p>
              )}
            </article>
          )}
        </>
      )}
    </div>
  );
}
