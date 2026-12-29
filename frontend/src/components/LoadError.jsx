// Báo không tải được, kèm nút tải lại. Không truyền onRetry khi thử lại cũng vô ích (ví dụ mục đã bị xoá).
export default function LoadError({ message, onRetry }) {
  return (
    <div className="alert alert-error load-error" role="alert">
      <span>{message}</span>
      {onRetry && (
        <button type="button" className="btn btn-secondary btn-sm" onClick={onRetry}>
          Thử lại
        </button>
      )}
    </div>
  );
}

/** Không tìm thấy hoặc không được xem: thử lại vẫn vậy. */
export const canRetry = (error) => error?.status !== 404 && error?.status !== 403;
