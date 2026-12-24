// Hiển thị snippet an toàn: chỉ cho phép thẻ <mark>, mọi thẻ HTML khác hiển thị như văn bản thuần.
import { Fragment } from "react";

export function parseMarkSegments(text) {
  const input = String(text ?? "");
  const parts = input.split(/(<\/?mark>)/gi);
  const segments = [];
  let depth = 0;

  for (const part of parts) {
    if (/^<mark>$/i.test(part)) {
      depth += 1;
      continue;
    }
    if (/^<\/mark>$/i.test(part)) {
      depth = Math.max(0, depth - 1);
      continue;
    }
    if (part) {
      segments.push({ text: part, marked: depth > 0 });
    }
  }

  return segments;
}

export default function SafeSnippet({ text }) {
  const segments = parseMarkSegments(text);

  return (
    <p className="search-snippet">
      {segments.map((segment, index) =>
        segment.marked ? (
          <mark key={index}>{segment.text}</mark>
        ) : (
          <Fragment key={index}>{segment.text}</Fragment>
        )
      )}
    </p>
  );
}
