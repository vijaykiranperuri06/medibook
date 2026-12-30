import { useState } from "react";
import Icon from "./Icon.jsx";

const WORDS = ["", "Poor", "Fair", "Good", "Very good", "Excellent"];

// Read-only stars, e.g. <Stars value={4.3} />
export function Stars({ value = 0, size = 16 }) {
  return (
    <span className="stars" aria-label={`${value} out of 5`}>
      {[1, 2, 3, 4, 5].map((n) => (
        <span key={n} className={`star ${value >= n - 0.25 ? "on" : value >= n - 0.75 ? "half" : ""}`}>
          <Icon name="star" size={size} />
        </span>
      ))}
    </span>
  );
}

// Clickable 1–5 star input with keyboard support
export default function StarRating({ label, value, onChange, size = 30 }) {
  const [hover, setHover] = useState(0);
  const shown = hover || value;
  return (
    <div className="star-input">
      <div className="star-input-label">{label}</div>
      <div className="star-row" role="radiogroup" aria-label={label} onMouseLeave={() => setHover(0)}>
        {[1, 2, 3, 4, 5].map((n) => (
          <button
            key={n}
            type="button"
            role="radio"
            aria-checked={value === n}
            aria-label={`${n} star${n > 1 ? "s" : ""}`}
            className={`star-btn ${shown >= n ? "on" : ""}`}
            onMouseEnter={() => setHover(n)}
            onClick={() => onChange(n)}
          >
            <Icon name="star" size={size} />
          </button>
        ))}
        <span className="star-word">{WORDS[shown] || "Tap to rate"}</span>
      </div>
    </div>
  );
}
