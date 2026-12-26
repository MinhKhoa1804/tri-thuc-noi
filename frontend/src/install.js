// Cài web như ứng dụng. Chrome, Edge báo bằng sự kiện khi cài được; iPhone không có sự kiện này,
// người dùng phải tự chọn trong menu Chia sẻ nên chỉ hiện lời hướng dẫn.
import { useSyncExternalStore } from "react";

let prompt = null; // sự kiện giữ lại để mở hộp thoại cài khi người dùng bấm nút
const listeners = new Set();

function setPrompt(next) {
  prompt = next;
  listeners.forEach((notify) => notify());
}

/** Gọi một lần khi khởi động, vì sự kiện có thể tới trước khi menu tài khoản được vẽ. */
export function watchInstall() {
  window.addEventListener("beforeinstallprompt", (event) => {
    event.preventDefault(); // không để trình duyệt tự hiện lời mời
    setPrompt(event);
  });
  window.addEventListener("appinstalled", () => setPrompt(null));
}

function subscribe(notify) {
  listeners.add(notify);
  return () => listeners.delete(notify);
}

// iPad mới tự nhận là máy Mac, nên phân biệt bằng màn hình cảm ứng
const isApple = /iPhone|iPad/.test(navigator.userAgent) || (/Mac/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
const isInstalled = window.matchMedia("(display-mode: standalone)").matches || navigator.standalone === true;

/** `install` là hàm mở hộp thoại cài (null nếu chưa cài được); `showAppleHint` là cần hướng dẫn cho iPhone, iPad. */
export function useInstall() {
  const current = useSyncExternalStore(subscribe, () => prompt);
  const install = current && (() => {
    setPrompt(null); // mỗi sự kiện chỉ mở được hộp thoại một lần
    current.prompt();
  });
  return { install, showAppleHint: isApple && !isInstalled };
}
