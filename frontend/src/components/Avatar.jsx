// Ảnh đại diện bằng chữ cái đầu của họ và tên: "Trần Vũ Hưng" -> "TH".
export function initials(fullName) {
  const words = fullName.split(/\s+/).filter((word) => /^\p{L}/u.test(word)); // bỏ số thứ tự như "01"
  const picked = words.length > 1 ? [words[0], words[words.length - 1]] : words;
  return picked.map((word) => word[0].toUpperCase()).join("") || "?";
}

export default function Avatar({ name, large = false }) {
  return (
    <span className={`avatar ${large ? "avatar-large" : ""}`} aria-hidden="true">
      {initials(name)}
    </span>
  );
}
