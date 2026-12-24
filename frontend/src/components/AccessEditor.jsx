// Form cấp quyền xem/tải cho tài liệu theo AccessRule (đúng một trong role hoặc class_id).
import { useEffect, useState } from "react";
import * as api from "../api.js";

const ROLE_OPTIONS = [
  { value: "student", label: "Vai trò: Học viên" },
  { value: "lecturer", label: "Vai trò: Giảng viên" },
];

function ruleKey(rule) {
  return rule.role ? `role:${rule.role}` : `class:${rule.class_id}`;
}

export default function AccessEditor({ documentId, initialAccess, classes, onSaved }) {
  // Chỉ lấy initialAccess lúc mở trang. Không đồng bộ lại khi tài liệu được sửa hoặc thêm
  // phiên bản, nếu không các quy tắc đang nhập mà chưa lưu sẽ bị mất.
  const [rules, setRules] = useState(() =>
    (initialAccess || []).map((r) => ({ ...r }))
  );
  const [targetType, setTargetType] = useState("role");
  const [targetRole, setTargetRole] = useState("student");
  const [targetClassId, setTargetClassId] = useState(() =>
    classes?.[0] ? String(classes[0].id) : ""
  );
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    if (!targetClassId && classes?.length > 0) {
      setTargetClassId(String(classes[0].id));
    }
  }, [classes, targetClassId]);

  function getTargetLabel(rule) {
    if (rule.role) {
      return rule.role === "lecturer"
        ? "Vai trò: Giảng viên"
        : "Vai trò: Học viên";
    }
    const found = (classes || []).find((c) => c.id === Number(rule.class_id));
    return found ? `Lớp: ${found.code} — ${found.name}` : `Lớp #${rule.class_id}`;
  }

  function handleAddRule() {
    setError("");
    setSuccess("");
    const newRule =
      targetType === "role"
        ? { role: targetRole, class_id: null, can_view: true, can_download: false }
        : {
            role: null,
            class_id: Number(targetClassId),
            can_view: true,
            can_download: false,
          };

    if (targetType === "class" && !newRule.class_id) {
      setError("Chưa có lớp nào để chọn.");
      return;
    }

    const key = ruleKey(newRule);
    if (rules.some((r) => ruleKey(r) === key)) {
      setError("Đối tượng này đã có trong danh sách phân quyền.");
      return;
    }
    setRules((prev) => [...prev, newRule]);
  }

  function handleToggleView(index, checked) {
    setSuccess("");
    setRules((prev) =>
      prev.map((rule, idx) => {
        if (idx !== index) return rule;
        return {
          ...rule,
          can_view: checked,
          // Bỏ "xem" thì tự động bỏ "tải".
          can_download: checked ? rule.can_download : false,
        };
      })
    );
  }

  function handleToggleDownload(index, checked) {
    setSuccess("");
    setRules((prev) =>
      prev.map((rule, idx) => {
        if (idx !== index) return rule;
        return {
          ...rule,
          can_download: checked,
          // Cho phép tải thì bắt buộc được xem.
          can_view: checked ? true : rule.can_view,
        };
      })
    );
  }

  function handleRemoveRule(index) {
    setSuccess("");
    setRules((prev) => prev.filter((_, idx) => idx !== index));
  }

  async function handleSave() {
    setError("");
    setSuccess("");
    setSaving(true);
    try {
      await api.setAccess(documentId, rules);
      setSuccess("Đã lưu phân quyền tài liệu.");
      if (typeof onSaved === "function") {
        await onSaved(rules);
      }
    } catch (err) {
      setError(err.message || "Không thể lưu phân quyền.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="access-editor">
      <div className="access-add-row">
        <select
          aria-label="Chọn loại đối tượng cấp quyền"
          value={targetType}
          onChange={(e) => setTargetType(e.target.value)}
        >
          <option value="role">Theo vai trò</option>
          <option value="class">Theo lớp</option>
        </select>

        {targetType === "role" ? (
          <select
            aria-label="Chọn vai trò"
            value={targetRole}
            onChange={(e) => setTargetRole(e.target.value)}
          >
            {ROLE_OPTIONS.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
        ) : (
          <select
            aria-label="Chọn lớp"
            value={targetClassId}
            onChange={(e) => setTargetClassId(e.target.value)}
            disabled={!classes || classes.length === 0}
          >
            {(!classes || classes.length === 0) && (
              <option value="">Chưa có lớp học</option>
            )}
            {(classes || []).map((cls) => (
              <option key={cls.id} value={cls.id}>
                {cls.code} — {cls.name}
              </option>
            ))}
          </select>
        )}

        <button
          type="button"
          className="btn btn-secondary btn-sm"
          onClick={handleAddRule}
          disabled={saving || (targetType === "class" && !targetClassId)}
        >
          + Thêm quy tắc
        </button>
      </div>

      {rules.length === 0 ? (
        <p className="muted access-empty">
          Chưa có quy tắc nào — tài liệu đang ở chế độ riêng tư (chỉ người tải
          lên và quản trị viên nhìn thấy).
        </p>
      ) : (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Đối tượng</th>
                <th>Được xem</th>
                <th>Được tải</th>
                <th className="col-actions">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {rules.map((rule, index) => (
                <tr key={ruleKey(rule)}>
                  <td>{getTargetLabel(rule)}</td>
                  <td>
                    <label className="checkbox-label">
                      <input
                        type="checkbox"
                        checked={Boolean(rule.can_view)}
                        onChange={(e) => handleToggleView(index, e.target.checked)}
                      />
                      <span>Xem</span>
                    </label>
                  </td>
                  <td>
                    <label className="checkbox-label">
                      <input
                        type="checkbox"
                        checked={Boolean(rule.can_download)}
                        onChange={(e) => handleToggleDownload(index, e.target.checked)}
                      />
                      <span>Tải</span>
                    </label>
                  </td>
                  <td className="col-actions">
                    <button
                      type="button"
                      className="btn btn-secondary btn-sm"
                      onClick={() => handleRemoveRule(index)}
                      disabled={saving}
                    >
                      Xoá
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}
      {success && (
        <div className="alert alert-success" role="status">
          {success}
        </div>
      )}

      <div className="form-actions">
        <button
          type="button"
          className="btn btn-primary"
          onClick={handleSave}
          disabled={saving}
        >
          {saving ? "Đang lưu..." : "Lưu phân quyền"}
        </button>
      </div>
    </div>
  );
}
