// Menu tài khoản ở góc phải thanh đầu trang: hồ sơ, mật khẩu, sáng/tối, đổi tài khoản, đăng xuất.
import { useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { ROLE_LABELS, useAuth } from "../AuthContext.jsx";
import { useInstall } from "../install.js";
import { THEMES, useTheme } from "../theme.js";
import Avatar from "./Avatar.jsx";

export default function UserMenu({ onOpen, onGuide }) {
  const { user, logout } = useAuth();
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const [theme, setTheme] = useTheme();
  const { install, showAppleHint } = useInstall();
  const rootRef = useRef(null);
  const buttonRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    function closeOutside(event) {
      if (!rootRef.current.contains(event.target)) setOpen(false);
    }
    function closeOnEscape(event) {
      if (event.key !== "Escape") return;
      setOpen(false);
      buttonRef.current.focus();
    }
    document.addEventListener("pointerdown", closeOutside);
    document.addEventListener("focusin", closeOutside);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("pointerdown", closeOutside);
      document.removeEventListener("focusin", closeOutside);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [open]);

  if (!user) return null;

  // Đổi tài khoản: người đăng nhập tiếp theo quay lại đúng trang này. Đăng xuất: bắt đầu lại từ Thư viện.
  // Không giữ phần ?... vì có thể là cuộc trò chuyện riêng của tài khoản cũ.
  return (
    <div className="user-menu" ref={rootRef}>
      <button
        ref={buttonRef}
        type="button"
        className="user-menu-button"
        aria-label={`Tài khoản: ${user.full_name}`}
        aria-expanded={open}
        aria-controls="user-menu-panel"
        onClick={() => {
          if (!open) onOpen();
          setOpen(!open);
        }}
      >
        <Avatar name={user.full_name} />
        <span aria-hidden="true">▾</span>
      </button>

      {open && (
        <div className="user-menu-panel" id="user-menu-panel">
          <div className="user-menu-head">
            <strong>{user.full_name}</strong>
            <span className="muted">
              {user.username} · {ROLE_LABELS[user.role] || user.role}
            </span>
          </div>
          <Link to="/account" className="user-menu-item" onClick={() => setOpen(false)}>
            Hồ sơ của tôi
          </Link>
          <Link to="/account/password" className="user-menu-item" onClick={() => setOpen(false)}>
            Đổi mật khẩu
          </Link>
          <button
            type="button"
            className="user-menu-item"
            onClick={() => {
              setOpen(false);
              onGuide();
            }}
          >
            Hướng dẫn sử dụng
          </button>
          {install && (
            <button
              type="button"
              className="user-menu-item"
              onClick={() => {
                setOpen(false);
                install();
              }}
            >
              Cài ứng dụng
            </button>
          )}
          {showAppleHint && (
            <p className="user-menu-hint muted">
              Cài ứng dụng: mở bằng Safari, bấm nút Chia sẻ rồi chọn Thêm vào Màn hình chính.
            </p>
          )}
          <fieldset className="theme-choice">
            <legend>Giao diện</legend>
            {THEMES.map(({ value, label }) => (
              <label key={value} className={theme === value ? "active" : ""}>
                <input
                  type="radio"
                  name="theme"
                  value={value}
                  checked={theme === value}
                  onChange={() => setTheme(value)}
                />
                {label}
              </label>
            ))}
          </fieldset>
          <button type="button" className="user-menu-item user-menu-split" onClick={() => logout(pathname)}>
            Đổi tài khoản
          </button>
          <button type="button" className="user-menu-item" onClick={() => logout("/")}>
            Đăng xuất
          </button>
        </div>
      )}
    </div>
  );
}
