// Modal tải lên tài liệu học liệu mới (PDF, DOCX, PPTX).
import { useEffect, useState } from "react";
import * as api from "../api.js";
import { useEscape } from "../escape.js";
import { DOCUMENT_KIND_OPTIONS } from "./DocumentMeta.jsx";
import SameFileWarning from "./SameFileWarning.jsx";

export default function LibraryUploadModal({
  open,
  courses,
  defaultCourseId,
  defaultChapterId,
  onClose,
  onUploaded,
}) {
  const [courseId, setCourseId] = useState("");
  const [chapterId, setChapterId] = useState("");
  const [title, setTitle] = useState("");
  const [author, setAuthor] = useState("");
  const [kind, setKind] = useState("bai_giang");
  const [licenseNote, setLicenseNote] = useState("");
  const [file, setFile] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!open) return;
    setCourseId(defaultCourseId ? String(defaultCourseId) : "");
    setChapterId(defaultChapterId ? String(defaultChapterId) : "");
    setTitle("");
    setAuthor("");
    setKind("bai_giang");
    setLicenseNote("");
    setFile(null);
    setError("");
  }, [open, defaultCourseId, defaultChapterId]);

  // Danh sách học phần có thể tải xong sau khi hộp này mở: chỉ điền học phần, không đụng tới phần đã nhập
  useEffect(() => {
    if (open && !courseId && courses?.[0]) setCourseId(String(courses[0].id));
  }, [open, courseId, courses]);

  // Esc chỉ đóng khi chưa nhập gì, để lỡ tay không mất phần đã nhập. Muốn bỏ thì bấm Huỷ
  const typed = Boolean(title || author || licenseNote || file);
  useEscape(open, () => {
    if (!typed && !submitting) onClose();
  });

  if (!open) return null;

  const selectedCourse = (courses || []).find(
    (c) => String(c.id) === String(courseId)
  );
  const chapters = selectedCourse?.chapters || [];

  function handleCourseChange(nextId) {
    setCourseId(nextId);
    setChapterId("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (!file) {
      setError("Vui lòng chọn tệp PDF, DOCX hoặc PPTX.");
      return;
    }
    if (!courseId || !title.trim() || !author.trim() || !licenseNote.trim()) {
      setError("Vui lòng nhập đầy đủ các trường bắt buộc.");
      return;
    }

    const formData = new FormData();
    formData.append("course_id", courseId);
    if (chapterId) formData.append("chapter_id", chapterId);
    formData.append("title", title.trim());
    formData.append("author", author.trim());
    formData.append("kind", kind);
    formData.append("license_note", licenseNote.trim());
    formData.append("file", file);

    setSubmitting(true);
    try {
      const created = await api.uploadDocument(formData);
      onUploaded(created);
    } catch (err) {
      // Hiển thị nguyên văn detail do API trả về (409, 413, 415, 422...).
      setError(err.message || "Không thể tải lên tài liệu.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="upload-modal-title"
    >
      <div className="card modal-card">
        <div className="modal-header">
          <h2 id="upload-modal-title">Tải lên học liệu mới</h2>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={onClose}
            disabled={submitting}
          >
            Đóng
          </button>
        </div>

        <div className="alert alert-info">
          Tài liệu mới tạo mặc định ở chế độ <strong>riêng tư</strong> (chỉ bạn và
          quản trị viên nhìn thấy). Sau khi tải lên, vui lòng cấp quyền để học
          viên có thể xem hoặc tải.
        </div>

        <form className="stack-form" onSubmit={handleSubmit}>
          <div className="form-grid-2">
            <div className="form-group">
              <label htmlFor="upload-course">Học phần *</label>
              <select
                id="upload-course"
                value={courseId}
                onChange={(e) => handleCourseChange(e.target.value)}
                required
                disabled={submitting}
              >
                {(courses || []).map((course) => (
                  <option key={course.id} value={course.id}>
                    {course.code} — {course.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="upload-chapter">Chương</label>
              <select
                id="upload-chapter"
                value={chapterId}
                onChange={(e) => setChapterId(e.target.value)}
                disabled={submitting || chapters.length === 0}
              >
                <option value="">Không gắn chương cụ thể</option>
                {chapters.map((ch) => (
                  <option key={ch.id} value={ch.id}>
                    {ch.title}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="upload-title">Tiêu đề tài liệu *</label>
            <input
              id="upload-title"
              type="text"
              placeholder="Ví dụ: Bài giảng Cây nhị phân"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              disabled={submitting}
            />
          </div>

          <div className="form-grid-2">
            <div className="form-group">
              <label htmlFor="upload-author">Tác giả *</label>
              <input
                id="upload-author"
                type="text"
                placeholder="Tên tác giả hoặc nhóm biên soạn"
                value={author}
                onChange={(e) => setAuthor(e.target.value)}
                required
                disabled={submitting}
              />
            </div>

            <div className="form-group">
              <label htmlFor="upload-kind">Loại tài liệu *</label>
              <select
                id="upload-kind"
                value={kind}
                onChange={(e) => setKind(e.target.value)}
                disabled={submitting}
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
            <label htmlFor="upload-license">Căn cứ được phép sử dụng *</label>
            <textarea
              id="upload-license"
              rows={2}
              placeholder="Ví dụ: Tài liệu nội bộ được phép sử dụng, hoặc CC BY 4.0 kèm nguồn..."
              value={licenseNote}
              onChange={(e) => setLicenseNote(e.target.value)}
              required
              disabled={submitting}
            />
          </div>

          <div className="form-group">
            <label htmlFor="upload-file">Tệp học liệu (PDF, DOCX, PPTX — tối đa 50 MB) *</label>
            <input
              id="upload-file"
              type="file"
              accept=".pdf,.docx,.pptx"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              required
              disabled={submitting}
            />
            {file && (
              <span className="muted field-hint">
                Đã chọn: {file.name} ({Math.max(1, Math.round(file.size / 1024))} KB)
              </span>
            )}
          </div>

          <SameFileWarning file={file} />

          {error && (
            <div className="alert alert-error" role="alert">
              {error}
            </div>
          )}

          <div className="form-actions">
            <button
              type="button"
              className="btn btn-secondary"
              onClick={onClose}
              disabled={submitting}
            >
              Huỷ
            </button>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={submitting}
            >
              {submitting ? "Đang tải lên..." : "Tải lên"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
