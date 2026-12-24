// Ngữ cảnh xác thực người dùng và component bảo vệ tuyến đường theo vai trò.
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { Link, Navigate, useLocation } from "react-router-dom";
import * as api from "./api.js";

const AuthContext = createContext(null);

export const ROLE_LABELS = {
  admin: "Quản trị viên",
  lecturer: "Giảng viên",
  student: "Học viên",
};

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sessionError, setSessionError] = useState("");

  const hydrateSession = useCallback(async () => {
    if (!api.getToken()) {
      setSessionError("");
      setLoading(false);
      return;
    }
    setLoading(true);
    setSessionError("");
    try {
      const profile = await api.me();
      setUser(profile);
    } catch (err) {
      if (err?.status === 401) {
        api.clearToken();
        setUser(null);
        setSessionError("");
      } else {
        // Lỗi mạng hoặc 5xx: giữ nguyên token để người dùng thử lại.
        setSessionError("Không kết nối được máy chủ");
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const unsubscribe = api.onUnauthorized(() => {
      setUser(null);
      setSessionError("");
    });
    hydrateSession();
    return unsubscribe;
  }, [hydrateSession]);

  const login = useCallback(async (username, password) => {
    await api.login(username, password);
    const profile = await api.me();
    setSessionError("");
    setUser(profile);
    return profile;
  }, []);

  const logout = useCallback(() => {
    api.logout();
    setSessionError("");
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider
      value={{ user, loading, sessionError, retrySession: hydrateSession, login, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth phải được gọi bên trong AuthProvider.");
  }
  return ctx;
}

export function ProtectedRoute({ roles, children }) {
  const { user, loading, sessionError, retrySession } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="state-card">
        <p>Đang kiểm tra phiên đăng nhập...</p>
      </div>
    );
  }

  if (sessionError) {
    return (
      <div className="card state-card" role="alert">
        <h2>{sessionError}</h2>
        <p className="muted">
          Không thể xác thực phiên đăng nhập lúc này. Phiên của bạn vẫn được giữ
          lại, vui lòng thử lại khi máy chủ sẵn sàng.
        </p>
        <button type="button" className="btn btn-primary" onClick={retrySession}>
          Thử lại
        </button>
      </div>
    );
  }

  if (!user) {
    const from = `${location.pathname}${location.search}${location.hash}`;
    return <Navigate to="/login" state={{ from }} replace />;
  }

  if (roles && !roles.includes(user.role)) {
    return (
      <div className="card state-card">
        <h2>Không có quyền truy cập</h2>
        <p className="muted">
          Trang này chỉ dành cho: {roles.map((role) => ROLE_LABELS[role].toLowerCase()).join(", ")}. Tài
          khoản hiện tại của bạn là <strong>{ROLE_LABELS[user.role] || user.role}</strong>.
        </p>
        <Link className="btn btn-primary" to="/">
          Về trang Thư viện
        </Link>
      </div>
    );
  }

  return children;
}
