// Phím Esc đóng thứ đang mở trên cùng: menu, hộp thoại, khung hướng dẫn.
import { useEffect, useRef } from "react";

const opened = []; // ngăn xếp: mở sau thì đóng trước, mỗi lần bấm chỉ đóng một thứ

document.addEventListener("keydown", (event) => {
  // Đang gõ dở một chữ bằng bộ gõ thì Esc là để bỏ chữ đó
  if (event.key !== "Escape" || event.isComposing || event.defaultPrevented) return;
  opened[opened.length - 1]?.();
});

/** Gọi onEscape khi bấm Esc trong lúc active. */
export function useEscape(active, onEscape) {
  const latest = useRef(onEscape);
  useEffect(() => {
    latest.current = onEscape;
  });
  useEffect(() => {
    if (!active) return undefined;
    const close = () => latest.current();
    opened.push(close);
    return () => {
      opened.splice(opened.indexOf(close), 1);
    };
  }, [active]);
}
