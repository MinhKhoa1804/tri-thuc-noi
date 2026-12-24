// Form đánh dấu sai, ghi chú và nhập câu trả lời đúng cho một bản ghi QaLog.
// Giữ bản nháp độc lập trong state nội bộ để không bị ghi đè khi danh sách tải lại.
import { useState } from "react";
import * as api from "../api.js";

export default function QaFlagForm({ log, onSaved, onCancel }) {
  const [flaggedWrong, setFlaggedWrong] = useState(Boolean(log.flagged_wrong));
  const [note, setNote] = useState(log.flag_note || "");
  const [correctedAnswer, setCorrectedAnswer] = useState(log.corrected_answer || "");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSaving(true);
    try {
      const updated = await api.flagQaLog(log.id, {
        flagged_wrong: flaggedWrong,
        note: note.trim(),
        corrected_answer: correctedAnswer.trim(),
      });
      onSaved(updated);
    } catch (err) {
      setError(err.message || "Không thể lưu đánh giá câu trả lời.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="stack-form qa-flag-form" onSubmit={handleSubmit}>
      <label className="checkbox-label">
        <input
          type="checkbox"
          checked={flaggedWrong}
          onChange={(e) => setFlaggedWrong(e.target.checked)}
          disabled={saving}
        />
        <span>Đánh dấu câu trả lời này là sai hoặc chưa chính xác</span>
      </label>

      <div className="form-group">
        <label htmlFor={`flag-note-${log.id}`}>Ghi chú cho nhóm / giảng viên</label>
        <textarea
          id={`flag-note-${log.id}`}
          rows={2}
          maxLength={1000}
          placeholder="Ví dụ: Mô hình nhầm độ phức tạp hoặc trích dẫn sai trang..."
          value={note}
          onChange={(e) => setNote(e.target.value)}
          readOnly={saving}
        />
      </div>

      <div className="form-group">
        <label htmlFor={`flag-corrected-${log.id}`}>Câu trả lời đúng (tuỳ chọn)</label>
        <textarea
          id={`flag-corrected-${log.id}`}
          rows={3}
          maxLength={2000}
          placeholder="Nhập câu trả lời chuẩn để tham khảo/cải thiện trợ lý..."
          value={correctedAnswer}
          onChange={(e) => setCorrectedAnswer(e.target.value)}
          readOnly={saving}
        />
      </div>

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}

      <div className="form-actions">
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={onCancel}
          disabled={saving}
        >
          Huỷ
        </button>
        <button type="submit" className="btn btn-primary btn-sm" disabled={saving}>
          {saving ? "Đang lưu..." : "Lưu đánh giá"}
        </button>
      </div>
    </form>
  );
}
