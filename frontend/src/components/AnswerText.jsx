// Hiển thị văn bản trả lời thuần (giữ xuống dòng, không render HTML) và biến [i] hợp lệ thành nút nguồn.
// Không biến a[1], arr[1] (dấu ngoặc dính liền sau chữ/số/gạch dưới) thành nút trích dẫn.
import { Fragment } from "react";

const WORD_CHAR_BEFORE = /[\p{L}\p{N}_]/u;

export function parseAnswerSegments(text, citationCount = 0) {
  const input = String(text ?? "");
  const segments = [];
  const pattern = /\[(\d+)\]/g;
  let lastIndex = 0;
  let match;

  while ((match = pattern.exec(input)) !== null) {
    const start = match.index;
    const raw = match[0];
    const num = Number(match[1]);
    const prevChar = start > 0 ? input[start - 1] : "";
    // "]" đứng trước: cặp ngoặc trước là nguồn ([1][2]) thì đây cũng là nguồn, còn là chỉ số
    // mảng (m[2][1]) thì đây cũng là chỉ số mảng.
    const followsIndex = prevChar === "]" && start !== lastIndex;
    const isAttachedToWord = WORD_CHAR_BEFORE.test(prevChar) || followsIndex;
    const hasCitation = Number.isInteger(num) && num >= 1 && num <= citationCount;

    if (!isAttachedToWord && hasCitation) {
      if (start > lastIndex) {
        segments.push({ type: "text", value: input.slice(lastIndex, start) });
      }
      segments.push({ type: "citation", index: num - 1, label: num, value: raw });
      lastIndex = start + raw.length;
    }
  }

  if (lastIndex < input.length) {
    segments.push({ type: "text", value: input.slice(lastIndex) });
  }

  return segments;
}

export default function AnswerText({
  text,
  citations = [],
  activeCitationIndex = null,
  onSelectCitation,
}) {
  const segments = parseAnswerSegments(text, citations.length);

  return (
    <div className="ask-answer-text">
      {segments.map((seg, idx) =>
        seg.type === "citation" ? (
          <button
            key={idx}
            type="button"
            className={`citation-ref ${
              activeCitationIndex === seg.index ? "active" : ""
            }`}
            title={`Xem nguồn [${seg.label}]: ${citations[seg.index].document_title}, trang ${citations[seg.index].page_no}`}
            onClick={() => onSelectCitation(seg.index)}
          >
            [{seg.label}]
          </button>
        ) : (
          <Fragment key={idx}>{seg.value}</Fragment>
        )
      )}
    </div>
  );
}
