// Grey placeholder blocks shown while data loads.
export default function Skeleton({ variant = "list", count = 3 }) {
  const items = Array.from({ length: count });
  if (variant === "grid") {
    return (
      <div className="medicine-grid">
        {items.map((_, i) => (
          <div key={i} className="card skeleton-card">
            <div className="sk sk-block" />
            <div className="sk sk-line w-80" />
            <div className="sk sk-line w-50" />
            <div className="sk sk-btn" />
          </div>
        ))}
      </div>
    );
  }
  return (
    <div className="list">
      {items.map((_, i) => (
        <div key={i} className="card skeleton-row">
          <div className="sk sk-circle" />
          <div className="sk-col">
            <div className="sk sk-line w-40" />
            <div className="sk sk-line w-70" />
            <div className="sk sk-line w-50" />
          </div>
        </div>
      ))}
    </div>
  );
}
