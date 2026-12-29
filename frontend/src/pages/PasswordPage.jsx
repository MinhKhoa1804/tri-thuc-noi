// Tự đổi mật khẩu.
import { useState } from "react";
import * as api from "../api.js";
import { useAuth } from "../AuthContext.jsx";
import PasswordField from "../components/PasswordField.jsx";

export default function PasswordPage() {
  const { user } = useAuth();
  const [form, setForm] = useState({ current: "", next: "", again: "" });
  const [message, setMessage] = useState(null); // { ok, text }
  const [saving, setSaving] = useState(false);
  const [shown, setShown] = useState({}); // ô nào đang hiện mật khẩu

  async function handleSubmit(event) {
    event.preventDefault();
    if (form.next !== form.again) {
      setMessage({ ok: false, text: "Hai lần nhập mật khẩu mới không giống nhau." });
      return;
    }
    setShown({}); // không để mật khẩu hiện trên màn hình trong lúc chờ
    setSaving(true);
    setMessage(null);
    try {
      await api.changePassword(form.current, form.next);
      setForm({ current: "", next: "", again: "" });
      setMessage({ ok: true, text: "Đã đổi mật khẩu. Các máy khác đang đăng nhập sẽ phải đăng nhập lại." });
    } catch (err) {
      setMessage({ ok: false, text: err.message || "Không đổi được mật khẩu." });
    } finally {
      setSaving(false);
    }
  }

  const fields = [
    { name: "current", label: "Mật khẩu hiện tại", autoComplete: "current-password" },
    { name: "next", label: "Mật khẩu mới (từ 8 ký tự)", autoComplete: "new-password", minLength: 8 },
    { name: "again", label: "Nhập lại mật khẩu mới", autoComplete: "new-password", minLength: 8 },
  ];

  return (
    <div className="admin-page">
      <div className="page-header">
        <div>
          <h1>Đổi mật khẩu</h1>
          <p className="muted">
            Tài khoản {user.username} ({user.full_name})
          </p>
        </div>
      </div>
      <form className="card account-card stack-form" onSubmit={handleSubmit}>
        {fields.map(({ name, label, ...rest }) => (
          <div className="form-group" key={name}>
            <label htmlFor={`password-${name}`}>{label}</label>
            <PasswordField
              id={`password-${name}`}
              shown={Boolean(shown[name])}
              onToggle={() => setShown({ ...shown, [name]: !shown[name] })}
              maxLength={72}
              required
              value={form[name]}
              onChange={(e) => setForm({ ...form, [name]: e.target.value })}
              {...rest}
            />
          </div>
        ))}
        {message && (
          <div className={message.ok ? "alert alert-success" : "alert alert-error"} role="alert">
            {message.text}
          </div>
        )}
        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={saving}>
            {saving ? "Đang lưu..." : "Đổi mật khẩu"}
          </button>
        </div>
      </form>
    </div>
  );
}
