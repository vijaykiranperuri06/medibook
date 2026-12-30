import { useState } from "react";
import Icon from "./Icon.jsx";

// Password box with an eye button inside it (like Instagram's login).
// The eye appears once something is typed; tap it to show / hide the password.
export default function PasswordInput({ id, name, value, onChange, autoComplete = "current-password", className = "", required = false, autoFocus = false }) {
  const [visible, setVisible] = useState(false);

  return (
    <div className="password-wrap">
      <input
        id={id}
        name={name}
        type={visible ? "text" : "password"}
        value={value}
        onChange={onChange}
        autoComplete={autoComplete}
        className={className}
        required={required}
        autoFocus={autoFocus}
        spellCheck={false}
        autoCapitalize="off"
      />
      {value && (
        <button
          type="button"
          className="eye-btn"
          onClick={() => setVisible((v) => !v)}
          aria-label={visible ? "Hide password" : "Show password"}
          aria-pressed={visible}
          title={visible ? "Hide password" : "Show password"}
        >
          <Icon name={visible ? "eyeOff" : "eye"} size={20} />
        </button>
      )}
    </div>
  );
}
