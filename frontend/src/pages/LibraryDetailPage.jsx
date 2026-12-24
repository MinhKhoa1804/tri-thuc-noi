// Trang chi tiết tài liệu: siêu dữ liệu, lịch sử phiên bản, tải xuống, sửa/xoá, tải bản mới, cấp quyền.
import { useCallback, useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import * as api from "../api.js";
import AccessEditor from "../components/AccessEditor.jsx";
import {
  DOCUMENT_KIND_OPTIONS,
  DocumentKindBadge,
  DocumentStatusBadge,
  formatLocalDateTime,
} from "../components/DocumentMeta.jsx";

export default function LibraryDetailPage() {
  const { id } = useParams();
  const location = useLocation();
  const navigate = useNavigate();

  const [doc, setDoc] = useState(null);
  const [courses, setCourses] = useState([]);
  const [classes, setClasses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");

  const [actionError, setActionError] = useState("");
  const [actionNotice, setActionNotice] = useState("");
  const [downloadingVersion, setDownloadingVersion] = useState(null);

  // Sửa thông tin tài liệu
  const [editing, setEditing] = useState(false);
  const [editTitle, setEditTitle] = useState("");
  const [editAuthor, setEditAuthor] = useState("");
  const [editKind, setEditKind] = useState("bai_giang");
  const [editLicense, setEditLicense] = useState("");
  const [editCourseId, setEditCourseId] = useState("");
  const [editChapterId, setEditChapterId] = useState("");
  const [savingEdit, setSavingEdit] = useState(false);

  // Tải phiên bản mới
  const [newVersionFile, setNewVersionFile] = useState(null);
  const [uploadingVersion, setUploadingVersion] = useState(false);

  // Xác nhận xoá tài liệu
  const [confirmDeleteOpen, setConfirmDeleteOpen] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const justUploaded = Boolean(location.state?.justUploaded);

  const syncEditForm = useCallback((detail) => {
    setEditTitle(detail.title || "");
    setEditAuthor(detail.author || "");
    setEditKind(detail.kind || "bai_giang");
    setEditLicense(detail.license_note || "");
    setEditCourseId(detail.course_id ? String(detail.course_id) : "");
    setEditChapterId(detail.chapter_id ? String(detail.chapter_id) : "");
  }, []);

  const loadDetail = useCallback(async () => {
    setLoading(true);
    setLoadError("");
    try {
      const [detail, courseList] = await Promise.all([
        api.getDocument(id),
        api.listCourses(),
      ]);
      setDoc(detail);
      setCourses(courseList);
      syncEditForm(detail);

      if (detail.can_manage) {
        try {
          const classList = await api.listClasses();
          setClasses(classList);
        } catch {
          setClasses([]);
        }
      }
    } catch (err) {
      setLoadError(err.message || "Không thể tải thông tin tài liệu.");
    } finally {
      setLoading(false);
    }
  }, [id, syncEditForm]);

  useEffect(() => {
    loadDetail();
  }, [loadDetail]);

  async function handleDownloadVersion(versionNo) {
    setActionError("");
    setActionNotice("");
    setDownloadingVersion(versionNo);
    try {
      const result = await api.downloadDocument(doc.id, versionNo);
      setActionNotice(`Đã tải xuống tệp: ${result.filename}`);
    } catch (err) {
      setActionError(err.message || "Không thể tải xuống tài liệu.");
    } finally {
      setDownloadingVersion(null);
    }
  }

  async function handleSaveEdit(event) {
    event.preventDefault();
    setActionError("");
    setActionNotice("");
    setSavingEdit(true);
    try {
      const updated = await api.updateDocument(doc.id, {
        title: editTitle.trim(),
        author: editAuthor.trim(),
        kind: editKind,
        license_note: editLicense.trim(),
        course_id: Number(editCourseId),
        chapter_id: editChapterId ? Number(editChapterId) : null,
      });
      setDoc(updated);
      syncEditForm(updated);
      setEditing(false);
      setActionNotice("Đã cập nhật thông tin tài liệu.");
    } catch (err) {
      setActionError(err.message || "Không thể cập nhật thông tin tài liệu.");
    } finally {
      setSavingEdit(false);
    }
  }

  async function handleUploadVersion(event) {
    event.preventDefault();
    setActionError("");
    setActionNotice("");
    if (!newVersionFile) {
      setActionError("Vui lòng chọn tệp phiên bản mới (PDF, DOCX hoặc PPTX).");
      return;
    }

    setUploadingVersion(true);
    try {
      const updated = await api.uploadVersion(doc.id, newVersionFile);
      setDoc(updated);
      setNewVersionFile(null);
      event.target.reset();
      setActionNotice(
        `Đã tải lên phiên bản v${updated.current_version.version_no}.`
      );
    } catch (err) {
      setActionError(err.message || "Không thể tải lên phiên bản mới.");
    } finally {
      setUploadingVersion(false);
    }
  }

  async function handleConfirmDelete() {
    setActionError("");
    setDeleting(true);
    try {
      await api.deleteDocument(doc.id);
      navigate("/", { replace: true });
    } catch (err) {
      setActionError(err.message || "Không thể xoá tài liệu.");
      setConfirmDeleteOpen(false);
      setDeleting(false);
    }
  }

  async function handleAccessSaved() {
    try {
      const refreshed = await api.getDocument(doc.id);
      setDoc(refreshed);
    } catch {
      // Giữ trạng thái hiện tại nếu làm mới nền thất bại.
    }
  }

  if (loading) {
    return (
      <div className="card state-card">
        <p className="muted">Đang tải thông tin tài liệu...</p>
      </div>
    );
  }

  if (loadError || !doc) {
    return (
      <div className="card state-card" role="alert">
        <h2>Không thể mở tài liệu</h2>
        <p className="muted">{loadError || "Tài liệu không tồn tại."}</p>
        <Link to="/" className="btn btn-primary">
          Quay lại Thư viện
        </Link>
      </div>
    );
  }

  const course = courses.find((c) => c.id === doc.course_id);
  const chapter = course?.chapters?.find((ch) => ch.id === doc.chapter_id);
  const editCourse = courses.find((c) => String(c.id) === String(editCourseId));
  const editChapters = editCourse?.chapters || [];
  const isPrivate = doc.can_manage && (!doc.access || doc.access.length === 0);

  return (
    <div className="detail-page">
      <div className="breadcrumb">
        <Link to="/" className="breadcrumb-link">
          ← Quay lại Thư viện
        </Link>
      </div>

      {isPrivate && (
        <div className="alert alert-info" role="status">
          {justUploaded ? (
            <>
              <strong>Tải lên thành công!</strong> Tài liệu mới mặc định ở chế độ
              riêng tư — hãy cấp quyền xem/tải ở mục <strong>Phân quyền truy cập</strong>{" "}
              bên dưới để học viên có thể nhìn thấy.
            </>
          ) : (
            <>
              Tài liệu này hiện ở chế độ <strong>riêng tư</strong> (chỉ bạn và quản
              trị viên nhìn thấy). Hãy thêm quy tắc ở mục{" "}
              <strong>Phân quyền truy cập</strong> bên dưới nếu muốn chia sẻ.
            </>
          )}
        </div>
      )}

      {actionError && (
        <div className="alert alert-error alert-sticky" role="alert">
          {actionError}
        </div>
      )}
      {actionNotice && (
        <div className="alert alert-success alert-sticky" role="status">
          {actionNotice}
        </div>
      )}

      {/* Thông tin chung */}
      <section className="card detail-card">
        <div className="detail-header">
          <div className="detail-title-group">
            <h1>{doc.title}</h1>
            <div className="doc-meta-row">
              <DocumentKindBadge kind={doc.kind} />
              <DocumentStatusBadge status={doc.current_version?.status} />
              <span className="badge badge-neutral">
                v{doc.current_version?.version_no || 1} ·{" "}
                {(doc.current_version?.file_type || "file").toUpperCase()}
              </span>
            </div>
          </div>

          <div className="detail-actions">
            {doc.can_download && (
              <button
                type="button"
                className="btn btn-primary btn-sm"
                onClick={() => handleDownloadVersion(doc.current_version?.version_no)}
                disabled={downloadingVersion !== null}
              >
                {downloadingVersion === doc.current_version?.version_no
                  ? "Đang tải..."
                  : "Tải bản mới nhất"}
              </button>
            )}
            {doc.can_manage && (
              <>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={() => {
                    setActionError("");
                    setActionNotice("");
                    setEditing((prev) => !prev);
                  }}
                >
                  {editing ? "Đóng sửa" : "Sửa thông tin"}
                </button>
                <button
                  type="button"
                  className="btn btn-danger btn-sm"
                  onClick={() => setConfirmDeleteOpen(true)}
                >
                  Xoá tài liệu
                </button>
              </>
            )}
          </div>
        </div>

        <dl className="meta-grid">
          <div>
            <dt>Học phần</dt>
            <dd>{course ? `${course.code} — ${course.name}` : `#${doc.course_id}`}</dd>
          </div>
          <div>
            <dt>Chương</dt>
            <dd>{chapter ? chapter.title : "Không gắn chương cụ thể"}</dd>
          </div>
          <div>
            <dt>Tác giả</dt>
            <dd>{doc.author}</dd>
          </div>
          <div>
            <dt>Cập nhật gần nhất</dt>
            <dd>{formatLocalDateTime(doc.current_version?.uploaded_at)}</dd>
          </div>
          <div className="meta-span-2">
            <dt>Căn cứ được phép sử dụng</dt>
            <dd>{doc.license_note}</dd>
          </div>
        </dl>

        {doc.can_manage && editing && (
          <form className="stack-form edit-form" onSubmit={handleSaveEdit}>
            <h3>Chỉnh sửa thông tin tài liệu</h3>
            <div className="form-grid-2">
              <div className="form-group">
                <label htmlFor="edit-course">Học phần</label>
                <select
                  id="edit-course"
                  value={editCourseId}
                  onChange={(e) => {
                    setEditCourseId(e.target.value);
                    setEditChapterId("");
                  }}
                  required
                  disabled={savingEdit}
                >
                  {courses.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.code} — {c.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label htmlFor="edit-chapter">Chương</label>
                <select
                  id="edit-chapter"
                  value={editChapterId}
                  onChange={(e) => setEditChapterId(e.target.value)}
                  disabled={savingEdit || editChapters.length === 0}
                >
                  <option value="">Không gắn chương cụ thể</option>
                  {editChapters.map((ch) => (
                    <option key={ch.id} value={ch.id}>
                      {ch.title}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="form-group">
              <label htmlFor="edit-title">Tiêu đề</label>
              <input
                id="edit-title"
                type="text"
                value={editTitle}
                onChange={(e) => setEditTitle(e.target.value)}
                required
                disabled={savingEdit}
              />
            </div>

            <div className="form-grid-2">
              <div className="form-group">
                <label htmlFor="edit-author">Tác giả</label>
                <input
                  id="edit-author"
                  type="text"
                  value={editAuthor}
                  onChange={(e) => setEditAuthor(e.target.value)}
                  required
                  disabled={savingEdit}
                />
              </div>
              <div className="form-group">
                <label htmlFor="edit-kind">Loại tài liệu</label>
                <select
                  id="edit-kind"
                  value={editKind}
                  onChange={(e) => setEditKind(e.target.value)}
                  disabled={savingEdit}
                >
                  {DOCUMENT_KIND_OPTIONS.map((item) => (
                    <option key={item.value} value={item.value}>
                      {item.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="form-group">
              <label htmlFor="edit-license">Căn cứ được phép sử dụng</label>
              <textarea
                id="edit-license"
                rows={2}
                value={editLicense}
                onChange={(e) => setEditLicense(e.target.value)}
                required
                disabled={savingEdit}
              />
            </div>

            <div className="form-actions">
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  syncEditForm(doc);
                  setEditing(false);
                }}
                disabled={savingEdit}
              >
                Huỷ
              </button>
              <button
                type="submit"
                className="btn btn-primary"
                disabled={savingEdit}
              >
                {savingEdit ? "Đang lưu..." : "Lưu thay đổi"}
              </button>
            </div>
          </form>
        )}
      </section>

      {/* Lịch sử phiên bản */}
      <section className="card detail-card">
        <div className="section-header">
          <h2>Lịch sử phiên bản</h2>
          <span className="muted">{doc.versions.length} phiên bản</span>
        </div>

        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Phiên bản</th>
                <th>Định dạng</th>
                <th>Trạng thái xử lý</th>
                <th>Thời gian tải lên</th>
                {doc.can_download && <th className="col-actions">Tải về</th>}
              </tr>
            </thead>
            <tbody>
              {doc.versions.map((ver, index) => (
                <tr key={ver.id}>
                  <td>
                    <strong>v{ver.version_no}</strong>
                    {index === 0 && (
                      <span className="badge badge-accent ml-6">Mới nhất</span>
                    )}
                  </td>
                  <td>{(ver.file_type || "file").toUpperCase()}</td>
                  <td>
                    <DocumentStatusBadge status={ver.status} />
                  </td>
                  <td>{formatLocalDateTime(ver.uploaded_at)}</td>
                  {doc.can_download && (
                    <td className="col-actions">
                      <button
                        type="button"
                        className="btn btn-secondary btn-sm"
                        onClick={() => handleDownloadVersion(ver.version_no)}
                        disabled={downloadingVersion !== null}
                      >
                        {downloadingVersion === ver.version_no
                          ? "Đang tải..."
                          : "Tải"}
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {doc.can_manage && (
          <form className="version-upload-form" onSubmit={handleUploadVersion}>
            <div className="form-group">
              <label htmlFor="new-version-file">
                Tải lên phiên bản mới (PDF, DOCX, PPTX — tối đa 50 MB)
              </label>
              <div className="version-upload-row">
                <input
                  id="new-version-file"
                  type="file"
                  accept=".pdf,.docx,.pptx"
                  onChange={(e) => setNewVersionFile(e.target.files?.[0] || null)}
                  disabled={uploadingVersion}
                />
                <button
                  type="submit"
                  className="btn btn-primary btn-sm"
                  disabled={uploadingVersion || !newVersionFile}
                >
                  {uploadingVersion ? "Đang tải lên..." : "Tải phiên bản mới"}
                </button>
              </div>
            </div>
          </form>
        )}
      </section>

      {/* Phân quyền (chỉ khi can_manage = true) */}
      {doc.can_manage && (
        <section className="card detail-card">
          <div className="section-header">
            <h2>Phân quyền truy cập</h2>
          </div>
          <AccessEditor
            key={doc.id}
            documentId={doc.id}
            initialAccess={doc.access}
            classes={classes}
            onSaved={handleAccessSaved}
          />
        </section>
      )}

      {/* Hộp xác nhận xoá tài liệu */}
      {confirmDeleteOpen && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-modal-title"
        >
          <div className="card modal-card modal-card-sm">
            <h2 id="delete-modal-title">Xác nhận xoá tài liệu</h2>
            <p className="muted">
              Bạn có chắc chắn muốn xoá tài liệu{" "}
              <strong>“{doc.title}”</strong> cùng toàn bộ lịch sử phiên bản?
              Thao tác này không thể hoàn tác.
            </p>
            <div className="form-actions">
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => setConfirmDeleteOpen(false)}
                disabled={deleting}
              >
                Huỷ
              </button>
              <button
                type="button"
                className="btn btn-danger"
                onClick={handleConfirmDelete}
                disabled={deleting}
              >
                {deleting ? "Đang xoá..." : "Xác nhận xoá"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
