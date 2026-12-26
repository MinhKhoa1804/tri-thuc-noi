// Hồ sơ của tôi: thông tin do quản trị viên quản lý chỉ để xem; email, điện thoại, giới thiệu thì tự sửa.
import { useEffect, useState } from "react";
import * as api from "../api.js";
import { ROLE_LABELS } from "../AuthContext.jsx";
import Avatar from "../components/Avatar.jsx";

const MAX_BIO = 300;

export default function ProfilePage() {
  const [profile, setProfile] = useState(null);
  const [form, setForm] = useState(null);
  const [message, setMessage] = useState(null); // { ok, text }
  const [saving, setSaving] = useState(false);

  function show(data) {
    setProfile(data);
    setForm({ email: data.email, phone: data.phone, bio: data.bio });
  }

  useEffect(() => {
    let active = true;
    api.getProfile().then(
      (data) => active && show(data),
      (err) => active && setMessage({ ok: false, text: err.message })
    );
    return () => {
      active = false;
    };
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();
    setSaving(true);
    setMessage(null);
    try {
      show(await api.saveProfile(form));
      setMessage({ ok: true, text: "Đã lưu hồ sơ." });
    } catch (err) {
      setMessage({ ok: false, text: err.message });
    } finally {
      setSaving(false);
    }
  }

  function edit(event) {
    setMessage(null);
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  const alert = message && (
    <div className={message.ok ? "alert alert-success" : "alert alert-error"} role="alert">
      {message.text}
    </div>
  );

  return (
    <div className="admin-page">
      <div className="page-header">
        <h1>Hồ sơ của tôi</h1>
      </div>
      {!profile && (alert || <p className="muted">Đang tải hồ sơ...</p>)}
      {profile && (
        <div className="profile-layout">
          <section className="card profile-card" aria-label="Thông tin tài khoản">
            <div className="profile-head">
              <Avatar name={profile.full_name} large />
              <div>
                <h2>{profile.full_name}</h2>
                <span className="badge">{ROLE_LABELS[profile.role] || profile.role}</span>
              </div>
            </div>
            <dl className="meta-grid">
              <div>
                <dt>Tên đăng nhập</dt>
                <dd>{profile.username}</dd>
              </div>
              <div>
                <dt>Lớp</dt>
                <dd>{profile.classes.join(", ") || "Chưa có lớp"}</dd>
              </div>
            </dl>
            <p className="muted field-hint">Thông tin ở khung này sai thì báo quản trị viên sửa.</p>
          </section>

          <form className="card profile-card" onSubmit={handleSubmit}>
            <h2>Thông tin thêm</h2>
            <p className="muted field-hint">Không bắt buộc. Hiện chỉ mình bạn thấy trong ứng dụng.</p>
            <div className="form-group">
              <label htmlFor="profile-email">Email</label>
              <input
                id="profile-email"
                name="email"
                type="email"
                autoComplete="email"
                maxLength={254}
                value={form.email}
                onChange={edit}
              />
            </div>
            <div className="form-group">
              <label htmlFor="profile-phone">Số điện thoại</label>
              <input
                id="profile-phone"
                name="phone"
                type="tel"
                autoComplete="tel"
                maxLength={20}
                value={form.phone}
                onChange={edit}
              />
            </div>
            <div className="form-group">
              <label htmlFor="profile-bio">Giới thiệu ngắn</label>
              <textarea id="profile-bio" name="bio" rows={3} maxLength={MAX_BIO} value={form.bio} onChange={edit} />
              <span className="muted field-hint">
                {form.bio.length}/{MAX_BIO}
              </span>
            </div>
            {alert}
            <div className="form-actions">
              <button type="submit" className="btn btn-primary" disabled={saving}>
                {saving ? "Đang lưu..." : "Lưu hồ sơ"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
