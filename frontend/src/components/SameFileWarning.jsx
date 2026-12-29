// Cảnh báo khi tệp vừa chọn đã có trong thư viện. Chỉ cảnh báo, vẫn tải lên được.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import * as api from "../api.js";

const MAX_BYTES = 100 * 1024 * 1024; // lớn hơn thì máy chủ cũng từ chối, khỏi đọc cả tệp vào bộ nhớ

/** Tính ngay trên máy người dùng, không phải gửi tệp đi. Trả null nếu trình duyệt không cho (web không có https). */
async function hashOf(file) {
  if (!globalThis.crypto?.subtle || file.size > MAX_BYTES) return null;
  const digest = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, "0")).join("");
}

export default function SameFileWarning({ file, exceptId }) {
  const [found, setFound] = useState([]);

  useEffect(() => {
    setFound([]);
    if (!file) return undefined;
    let active = true;
    hashOf(file)
      .then((hash) => (hash ? api.findSameFile(hash) : []))
      .then((list) => active && setFound(list.filter((doc) => doc.id !== exceptId)))
      .catch(() => {}); // không kiểm tra được thì thôi, không cản việc tải lên
    return () => {
      active = false;
    };
  }, [file, exceptId]);

  if (found.length === 0) return null;
  return (
    <div className="alert alert-warning" role="status">
      Tệp này đã có trong thư viện:{" "}
      {found.map((doc, index) => (
        <span key={doc.id}>
          {index > 0 && ", "}
          <Link to={`/documents/${doc.id}`} target="_blank">
            {doc.title}
          </Link>
        </span>
      ))}
      . Bạn vẫn có thể tải lên.
    </div>
  );
}
