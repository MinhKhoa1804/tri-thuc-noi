// Trang Thư viện học liệu: cây học phần -> chương, bộ lọc, danh sách tài liệu, tải lên.
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import * as api from "../api.js";
import { hasRole, useAuth } from "../AuthContext.jsx";
import {
  DOCUMENT_KIND_OPTIONS,
  DocumentKindBadge,
  DocumentStatusBadge,
  VERSION_STATUS_OPTIONS,
  formatLocalDateTime,
} from "../components/DocumentMeta.jsx";
import LibraryUploadModal from "../components/LibraryUploadModal.jsx";
import LoadError from "../components/LoadError.jsx";
import { readingPage, rememberLibrary } from "../progress.js";

/** Địa chỉ do người dùng sửa được: mã không phải số, lựa chọn không có trong danh sách thì coi như không lọc. */
const idIn = (params, name) => (/^\d{1,9}$/.test(params.get(name)) ? params.get(name) : "");
const optionIn = (params, name, options) => options.find((item) => item.value === params.get(name))?.value ?? "";

export default function LibraryPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const canUpload = hasRole(user, ["lecturer", "admin"]);

  const [courses, setCourses] = useState([]);
  const [expandedCourses, setExpandedCourses] = useState({});

  // Bộ lọc nằm trên địa chỉ nên mở tài liệu rồi quay lại, tải lại trang hay gửi đường dẫn đều giữ nguyên
  const [params, setParams] = useSearchParams();
  const selectedCourseId = idIn(params, "course_id");
  const selectedChapterId = idIn(params, "chapter_id");
  const appliedQuery = params.get("q") ?? "";
  const kindFilter = optionIn(params, "kind", DOCUMENT_KIND_OPTIONS);
  const statusFilter = optionIn(params, "status", VERSION_STATUS_OPTIONS);
  const [searchInput, setSearchInput] = useState(appliedQuery);

  const [documents, setDocuments] = useState([]);
  const [loadingCourses, setLoadingCourses] = useState(true);
  const [loadingDocs, setLoadingDocs] = useState(true);
  const [coursesError, setCoursesError] = useState("");
  const [docsError, setDocsError] = useState("");
  const [error, setError] = useState(""); // lỗi khi tải tệp về máy
  const [downloadingId, setDownloadingId] = useState(null);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [notice, setNotice] = useState("");

  const fetchCourses = useCallback(async () => {
    setLoadingCourses(true);
    setCoursesError("");
    try {
      const list = await api.listCourses();
      setCourses(list);
      setExpandedCourses(Object.fromEntries(list.map((course) => [course.id, true])));
    } catch (err) {
      setCoursesError(err.message || "Không tải được danh sách học phần.");
    } finally {
      setLoadingCourses(false);
    }
  }, []);

  useEffect(() => {
    fetchCourses();
  }, [fetchCourses]);

  useEffect(() => {
    const search = params.toString();
    rememberLibrary(search ? `?${search}` : "");
  }, [params]);

  // Bấm "Thư viện" trên thanh đầu trang hoặc nút Lùi: ô tìm phải khớp với danh sách đang hiện.
  // Từ khoá do chính ô tìm vừa gửi thì bỏ qua, nếu không chữ gõ thêm trong lúc chờ và dấu cách cuối sẽ bị mất.
  const sentQuery = useRef(appliedQuery);
  useEffect(() => {
    if (appliedQuery !== sentQuery.current) setSearchInput(appliedQuery);
    sentQuery.current = appliedQuery;
  }, [appliedQuery]);

  // Lọc ngay khi gõ: chờ 250 ms sau lần gõ cuối để không gọi máy chủ theo từng phím
  useEffect(() => {
    if (searchInput.trim() === appliedQuery) return undefined;
    const timer = setTimeout(applySearch, 250);
    return () => clearTimeout(timer);
    // params có ở đây để hẹn giờ luôn dùng bộ lọc mới nhất
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchInput, params]);

  // Đánh số lượt gọi: bấm nhanh nhiều học phần thì chỉ nhận câu trả lời của lượt cuối.
  const latestFetch = useRef(0);

  const fetchDocuments = useCallback(async () => {
    const turn = ++latestFetch.current;
    setLoadingDocs(true);
    setDocsError("");
    try {
      const list = await api.listDocuments({
        course_id: selectedCourseId || undefined,
        chapter_id: selectedChapterId || undefined,
        q: appliedQuery || undefined,
      });
      if (turn === latestFetch.current) setDocuments(list);
    } catch (err) {
      if (turn === latestFetch.current) {
        setDocsError(err.message || "Không tải được danh sách tài liệu.");
      }
    } finally {
      if (turn === latestFetch.current) setLoadingDocs(false);
    }
  }, [selectedCourseId, selectedChapterId, appliedQuery]);

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  const courseMap = useMemo(() => {
    const map = {};
    courses.forEach((c) => {
      map[c.id] = c;
    });
    return map;
  }, [courses]);

  const chapterMap = useMemo(() => {
    const map = {};
    courses.forEach((c) => {
      (c.chapters || []).forEach((ch) => {
        map[ch.id] = ch;
      });
    });
    return map;
  }, [courses]);

  const filteredDocuments = useMemo(() => {
    return documents.filter((doc) => {
      if (kindFilter && doc.kind !== kindFilter) return false;
      if (statusFilter && doc.current_version?.status !== statusFilter) return false;
      return true;
    });
  }, [documents, kindFilter, statusFilter]);

  function toggleCourse(courseId) {
    setExpandedCourses((prev) => ({
      ...prev,
      [courseId]: !prev[courseId],
    }));
  }

  /** Đổi một phần bộ lọc, phần không nhắc tới giữ nguyên. Thay địa chỉ tại chỗ để nút Lùi không đi qua từng lần lọc. */
  function changeFilters(changes) {
    const next = new URLSearchParams(params);
    for (const [name, value] of Object.entries(changes)) {
      if (value) next.set(name, value);
      else next.delete(name);
    }
    setParams(next, { replace: true });
  }

  function selectAll() {
    changeFilters({ course_id: "", chapter_id: "" });
  }

  function selectCourse(courseId) {
    changeFilters({ course_id: courseId, chapter_id: "" });
    setExpandedCourses((prev) => ({ ...prev, [courseId]: true }));
  }

  function selectChapter(courseId, chapterId) {
    changeFilters({ course_id: courseId, chapter_id: chapterId });
  }

  function applySearch() {
    sentQuery.current = searchInput.trim();
    changeFilters({ q: sentQuery.current });
  }

  /** Bấm Enter thì lọc luôn, không chờ. */
  function handleSearchSubmit(event) {
    event.preventDefault();
    applySearch();
  }

  function handleResetFilters() {
    setSearchInput("");
    setParams({}, { replace: true });
  }

  function handleRetry() {
    if (coursesError) fetchCourses();
    if (docsError) fetchDocuments();
  }

  async function handleDownload(doc) {
    setError("");
    setNotice("");
    setDownloadingId(doc.id);
    try {
      const result = await api.downloadDocument(doc.id);
      setNotice(`Đã tải xuống tệp: ${result.filename}`);
    } catch (err) {
      setError(err.message || "Không thể tải xuống tài liệu.");
    } finally {
      setDownloadingId(null);
    }
  }

  function handleUploaded(created) {
    setUploadOpen(false);
    navigate(`/documents/${created.id}`, { state: { justUploaded: true } });
  }

  const activeScopeTitle = selectedChapterId
    ? chapterMap[selectedChapterId]?.title || "Chương đã chọn"
    : selectedCourseId
      ? courseMap[selectedCourseId]?.name || "Học phần đã chọn"
      : "Tất cả tài liệu";

  return (
    <div className="library-page">
      <div className="page-header">
        <div>
          <h1>Thư viện học liệu</h1>
          <p className="muted">
            Tra cứu giáo trình, bài giảng, slide và đề cương theo từng học phần.
          </p>
        </div>
        {canUpload && (
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => setUploadOpen(true)}
          >
            + Tải lên học liệu
          </button>
        )}
      </div>

      <div className="library-layout">
        {/* Cây học phần -> chương bên trái */}
        <aside className="card course-tree" aria-label="Cây học phần và chương">
          <div className="course-tree-header">
            <h2>Học phần</h2>
          </div>

          {loadingCourses ? (
            <p className="muted">Đang tải danh sách học phần...</p>
          ) : (
            <ul className="tree-root">
              <li>
                <button
                  type="button"
                  className={`tree-node ${
                    !selectedCourseId && !selectedChapterId ? "active" : ""
                  }`}
                  onClick={selectAll}
                >
                  Tất cả học liệu
                </button>
              </li>

              {courses.map((course) => {
                const isExpanded = Boolean(expandedCourses[course.id]);
                const isCourseActive =
                  String(selectedCourseId) === String(course.id) &&
                  !selectedChapterId;

                return (
                  <li key={course.id} className="tree-course-item">
                    <div className="tree-course-row">
                      <button
                        type="button"
                        className="tree-toggle"
                        aria-label={isExpanded ? "Thu gọn chương" : "Mở rộng chương"}
                        aria-expanded={isExpanded}
                        onClick={() => toggleCourse(course.id)}
                      >
                        {isExpanded ? "▾" : "▸"}
                      </button>
                      <button
                        type="button"
                        className={`tree-node tree-course-btn ${
                          isCourseActive ? "active" : ""
                        }`}
                        onClick={() => selectCourse(course.id)}
                      >
                        <span className="tree-code">{course.code}</span>
                        <span>{course.name}</span>
                      </button>
                    </div>

                    {isExpanded && (course.chapters || []).length > 0 && (
                      <ul className="tree-children">
                        {[...course.chapters]
                          .sort((a, b) => a.order - b.order)
                          .map((chapter) => {
                            const isChapterActive =
                              String(selectedChapterId) === String(chapter.id);
                            return (
                              <li key={chapter.id}>
                                <button
                                  type="button"
                                  className={`tree-node tree-chapter-btn ${
                                    isChapterActive ? "active" : ""
                                  }`}
                                  onClick={() =>
                                    selectChapter(course.id, chapter.id)
                                  }
                                >
                                  {chapter.title}
                                </button>
                              </li>
                            );
                          })}
                      </ul>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </aside>

        {/* Khu vực bộ lọc và danh sách tài liệu */}
        <section className="library-content">
          <div className="card filter-card">
            <form className="filter-bar" onSubmit={handleSearchSubmit}>
              <input
                type="search"
                aria-label="Tìm tài liệu theo tiêu đề hoặc tác giả"
                placeholder="Tìm theo tiêu đề, tác giả..."
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
              />

              <select
                aria-label="Lọc theo loại tài liệu"
                value={kindFilter}
                onChange={(e) => changeFilters({ kind: e.target.value })}
              >
                <option value="">Mọi loại tài liệu</option>
                {DOCUMENT_KIND_OPTIONS.map((item) => (
                  <option key={item.value} value={item.value}>
                    {item.label}
                  </option>
                ))}
              </select>

              <select
                aria-label="Lọc theo trạng thái xử lý"
                value={statusFilter}
                onChange={(e) => changeFilters({ status: e.target.value })}
              >
                <option value="">Mọi trạng thái</option>
                {VERSION_STATUS_OPTIONS.map((item) => (
                  <option key={item.value} value={item.value}>
                    {item.label}
                  </option>
                ))}
              </select>

              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={handleResetFilters}
              >
                Đặt lại
              </button>
            </form>
          </div>

          {(docsError || coursesError) && <LoadError message={docsError || coursesError} onRetry={handleRetry} />}
          {error && (
            <div className="alert alert-error" role="alert">
              {error}
            </div>
          )}
          {notice && (
            <div className="alert alert-success" role="status">
              {notice}
            </div>
          )}

          <div className="card list-card">
            <div className="list-header">
              <h2>{activeScopeTitle}</h2>
              <span className="muted">
                {loadingDocs ? "Đang tải..." : !docsError && `${filteredDocuments.length} tài liệu`}
              </span>
            </div>

            {loadingDocs ? (
              <p className="muted list-empty">Đang tải danh sách tài liệu...</p>
            ) : docsError ? null : filteredDocuments.length === 0 ? (
              <p className="muted list-empty">
                Không có tài liệu phù hợp với bộ lọc hiện tại.
              </p>
            ) : (
              <div className="doc-list">
                {filteredDocuments.map((doc) => {
                  const course = courseMap[doc.course_id];
                  const chapter = chapterMap[doc.chapter_id];
                  const version = doc.current_version;
                  const resumeAt = readingPage(user.id, doc.id, version?.id);

                  return (
                    <article key={doc.id} className="doc-item">
                      <div className="doc-item-main">
                        <Link to={`/documents/${doc.id}`} className="doc-title-link">
                          {doc.title}
                        </Link>
                        <div className="doc-meta-row">
                          <DocumentKindBadge kind={doc.kind} />
                          <DocumentStatusBadge status={version?.status} />
                          <span className="badge badge-neutral">
                            v{version?.version_no || 1} ·{" "}
                            {(version?.file_type || "file").toUpperCase()}
                          </span>
                          {doc.can_manage && (
                            <span className="badge badge-accent">Quản lý</span>
                          )}
                        </div>
                        <p className="doc-subtext muted">
                          Tác giả: <strong>{doc.author}</strong>
                          {course ? ` · ${course.code}` : ""}
                          {chapter ? ` · ${chapter.title}` : ""}
                          {version?.uploaded_at
                            ? ` · Cập nhật: ${formatLocalDateTime(version.uploaded_at)}`
                            : ""}
                        </p>
                      </div>

                      <div className="doc-item-actions">
                        {resumeAt && (
                          <Link to={`/read/${version.id}/${resumeAt}`} className="btn btn-secondary btn-sm">
                            Đọc tiếp trang {resumeAt}
                          </Link>
                        )}
                        <Link
                          to={`/documents/${doc.id}`}
                          className="btn btn-secondary btn-sm"
                        >
                          Chi tiết
                        </Link>
                        {doc.can_download && (
                          <button
                            type="button"
                            className="btn btn-primary btn-sm"
                            onClick={() => handleDownload(doc)}
                            disabled={downloadingId === doc.id}
                          >
                            {downloadingId === doc.id ? "Đang tải..." : "Tải"}
                          </button>
                        )}
                      </div>
                    </article>
                  );
                })}
              </div>
            )}
          </div>
        </section>
      </div>

      <LibraryUploadModal
        open={uploadOpen}
        courses={courses}
        defaultCourseId={selectedCourseId}
        defaultChapterId={selectedChapterId}
        onClose={() => setUploadOpen(false)}
        onUploaded={handleUploaded}
      />
    </div>
  );
}
