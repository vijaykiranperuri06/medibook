// Small building blocks shared by all dashboards
import Icon from "./Icon.jsx";

export function DashHeader({ eyebrow, title, subtitle, children }) {
  return (
    <div className="dash-header">
      <div>
        {eyebrow && <div className="dash-eyebrow">{eyebrow}</div>}
        <h1>{title}</h1>
        {subtitle && <p className="muted">{subtitle}</p>}
      </div>
      {children && <div className="dash-header-actions">{children}</div>}
    </div>
  );
}

export function StatCard({ icon, label, value, hint, tone = "teal" }) {
  return (
    <div className={`stat-card tone-${tone}`}>
      <span className="stat-icon">
        <Icon name={icon} size={20} />
      </span>
      <div>
        <div className="stat-value">{value}</div>
        <div className="stat-label">{label}</div>
        {hint && <div className="stat-hint">{hint}</div>}
      </div>
    </div>
  );
}

export function StatGrid({ children }) {
  return <div className="stat-grid">{children}</div>;
}

// Horizontal bars: items = [{label, value, display?}]
export function BarList({ items, emptyText = "No data yet" }) {
  const max = Math.max(1, ...items.map((i) => Number(i.value) || 0));
  if (!items.length) return <p className="muted small">{emptyText}</p>;
  return (
    <div className="bar-list">
      {items.map((i) => (
        <div key={i.label} className="bar-row">
          <span className="bar-label">{i.label}</span>
          <span className="bar-track">
            <span style={{ width: `${(Number(i.value) / max) * 100}%` }} />
          </span>
          <span className="bar-value">{i.display ?? i.value}</span>
        </div>
      ))}
    </div>
  );
}

export function Panel({ title, action, children, className = "" }) {
  return (
    <section className={`card panel ${className}`}>
      {(title || action) && (
        <div className="panel-head">
          {title && <h3>{title}</h3>}
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

export function ConditionChips({ conditions = [], allergies, empty = "No conditions reported" }) {
  if (!conditions.length && !allergies) return <span className="muted small">{empty}</span>;
  return (
    <div className="chips tight">
      {conditions.map((c) => (
        <span key={c} className="chip chip-warn">
          {c}
        </span>
      ))}
      {allergies && (
        <span className="chip chip-danger">
          <Icon name="info" size={13} /> Allergy: {allergies}
        </span>
      )}
    </div>
  );
}
