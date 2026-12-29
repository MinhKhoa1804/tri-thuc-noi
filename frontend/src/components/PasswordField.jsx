// Ô mật khẩu có nút Hiện/Ẩn.
export default function PasswordField({ shown, onToggle, disabled, ...rest }) {
  return (
    <div className="password-field">
      <input {...rest} type={shown ? "text" : "password"} autoCapitalize="none" spellCheck={false} disabled={disabled} />
      <button type="button" aria-label={shown ? "Ẩn mật khẩu" : "Hiện mật khẩu"} disabled={disabled} onClick={onToggle}>
        {shown ? "Ẩn" : "Hiện"}
      </button>
    </div>
  );
}
