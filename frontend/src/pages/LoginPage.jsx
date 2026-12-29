// Trang đăng nhập hệ thống Thư viện học liệu số.
import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { ROLE_LABELS, useAuth } from "../AuthContext.jsx";
import { USE_MOCK } from "../api.js";
import { MOCK_USERS } from "../mocks/index.js";

// Đánh dấu trang mở ra ngay sau khi đăng nhập, để ProtectedRoute biết đường đưa về Thư viện nếu tài khoản
// này không được vào (ví dụ đang ở Quản trị thì đổi sang tài khoản học viên).
const AFTER_LOGIN = { afterLogin: true };

export default function LoginPage() {
  const { user, loading, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = location.state?.from || "/";

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  if (!loading && user) {
    return <Navigate to={redirectTo} state={AFTER_LOGIN} replace />;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    if (!username.trim() || !password) {
      setError("Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.");
      return;
    }

    setShowPassword(false); // không để mật khẩu hiện trên màn hình trong lúc chờ
    setSubmitting(true);
    try {
      await login(username.trim(), password);
      navigate(redirectTo, { replace: true, state: AFTER_LOGIN });
    } catch (err) {
      setError(err.message || "Đăng nhập thất bại. Vui lòng thử lại.");
    } finally {
      setSubmitting(false);
    }
  }

  function fillMockAccount(account) {
    setUsername(account.username);
    setPassword(account.password);
    setError("");
  }

  return (
    <div className="login-page">
      <div className="card login-card">
        <div className="login-header">
          <div className="login-logos">
            <img
              src="/hoc-vien.svg"
              alt="Logo Học viện Kỹ thuật và Công nghệ An ninh"
              className="login-logo"
            />
            <img src="/logo.webp" alt="Logo Tri Thức Nội" className="login-logo" />
          </div>
          <p className="login-school">Học viện Kỹ thuật và Công nghệ An ninh</p>
          <h1>Tri Thức Nội</h1>
          <p className="muted">Thư viện học liệu số &amp; trợ lý học tập</p>
        </div>

        <form className="login-form" onSubmit={handleSubmit}>
          <div className="form-group">
            <label htmlFor="username">Tên đăng nhập</label>
            <input
              id="username"
              name="username"
              type="text"
              autoComplete="username"
              autoCapitalize="none"
              autoCorrect="off"
              spellCheck={false}
              placeholder="Ví dụ: gv01"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              disabled={submitting}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="password">Mật khẩu</label>
            <div className="password-field">
              <input
                id="password"
                name="password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                autoCapitalize="none"
                spellCheck={false}
                placeholder="Nhập mật khẩu"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                disabled={submitting}
                required
              />
              <button
                type="button"
                aria-label={showPassword ? "Ẩn mật khẩu" : "Hiện mật khẩu"}
                disabled={submitting}
                onClick={() => setShowPassword(!showPassword)}
              >
                {showPassword ? "Ẩn" : "Hiện"}
              </button>
            </div>
          </div>

          {location.state?.expired && !error && (
            <div className="alert alert-info" role="status">
              Phiên đăng nhập đã hết hạn. Đăng nhập lại để về đúng trang đang mở.
            </div>
          )}

          {error && (
            <div className="alert alert-error" role="alert">
              {error}
            </div>
          )}

          <button
            type="submit"
            className="btn btn-primary btn-block"
            disabled={submitting}
          >
            {submitting ? "Đang đăng nhập..." : "Đăng nhập"}
          </button>
        </form>

        {USE_MOCK && (
          <div className="mock-hint">
            <div className="mock-hint-title">
              Tài khoản giả lập (mật khẩu: <code>123</code>)
            </div>
            <div className="mock-account-list">
              {MOCK_USERS.map((account) => (
                <button
                  key={account.username}
                  type="button"
                  className="mock-account-btn"
                  onClick={() => fillMockAccount(account)}
                >
                  <span>
                    <strong>{account.username}</strong> — {account.full_name}
                  </span>
                  <span className="badge">
                    {ROLE_LABELS[account.role] || account.role}
                  </span>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
