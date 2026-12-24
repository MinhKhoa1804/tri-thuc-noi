// Nút xoá hai bước: bấm lần đầu để hỏi lại, bấm lần nữa mới xoá.
import { useState } from "react";

export default function DeleteButton({ label, disabled, onDelete }) {
  const [asking, setAsking] = useState(false);
  if (!asking) {
    return (
      <button type="button" className="btn btn-secondary btn-sm" disabled={disabled} onClick={() => setAsking(true)}>
        {label}
      </button>
    );
  }
  return (
    <span className="study-confirm">
      <button
        type="button"
        className="btn btn-danger btn-sm"
        disabled={disabled}
        onClick={() => {
          setAsking(false);
          onDelete();
        }}
      >
        Xoá hẳn
      </button>
      <button type="button" className="btn btn-secondary btn-sm" onClick={() => setAsking(false)}>
        Thôi
      </button>
    </span>
  );
}
