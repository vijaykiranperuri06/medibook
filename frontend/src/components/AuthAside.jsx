import Icon from "./Icon.jsx";

// Left-hand panel on the login and sign-up pages
export default function AuthAside() {
  const points = [
    { icon: "calendar", text: "Book appointments with verified doctors" },
    { icon: "pill", text: "Order medicines with doorstep delivery" },
    { icon: "heart", text: "Follow your favourite doctors and hospitals" },
  ];
  return (
    <aside className="auth-aside">
      <div className="brand brand-light">
        <span className="brand-mark">
          <Icon name="plus" size={18} stroke={3} />
        </span>
        <span className="brand-text">
          Medi<b>Book</b>
        </span>
      </div>
      <h2>Your health, organised.</h2>
      <ul>
        {points.map((p) => (
          <li key={p.text}>
            <span className="aside-icon">
              <Icon name={p.icon} size={18} />
            </span>
            {p.text}
          </li>
        ))}
      </ul>
    </aside>
  );
}
