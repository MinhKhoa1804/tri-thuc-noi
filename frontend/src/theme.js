// Chế độ sáng/tối. Lựa chọn nhớ theo trình duyệt; màu nằm trong styles.css, chọn theo <html data-theme="...">.
// index.html đặt sẵn data-theme trước khi vẽ để không bị nháy sáng; sửa quy tắc ở đây thì sửa cả ở đó.
import { useEffect, useState } from "react";

const KEY = "ttn_theme";
const darkDevice = window.matchMedia("(prefers-color-scheme: dark)");

export const THEMES = [
  { value: "light", label: "Sáng" },
  { value: "dark", label: "Tối" },
  { value: "system", label: "Theo máy" },
];

function readChoice() {
  try {
    const saved = localStorage.getItem(KEY);
    return THEMES.some((theme) => theme.value === saved) ? saved : "system";
  } catch {
    return "system"; // trình duyệt chặn bộ nhớ: vẫn dùng được, chỉ không nhớ lựa chọn
  }
}

function apply(choice) {
  const dark = choice === "dark" || (choice === "system" && darkDevice.matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
}

/** Đổi theo máy ngay khi máy đổi chế độ, và theo thẻ khác của cùng trình duyệt. Gọi một lần khi khởi động. */
export function watchTheme() {
  const refresh = () => apply(readChoice());
  refresh();
  darkDevice.addEventListener("change", refresh);
  window.addEventListener("storage", refresh);
}

export function useTheme() {
  const [choice, setChoice] = useState(readChoice);
  useEffect(() => {
    const sync = () => setChoice(readChoice());
    window.addEventListener("storage", sync);
    return () => window.removeEventListener("storage", sync);
  }, []);

  function choose(next) {
    try {
      localStorage.setItem(KEY, next);
    } catch {
      // như trên: không nhớ được thì thôi
    }
    setChoice(next);
    apply(next);
  }
  return [choice, choose];
}
