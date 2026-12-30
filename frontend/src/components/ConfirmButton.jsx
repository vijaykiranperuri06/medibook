import { useEffect, useRef, useState } from "react";

// Two-tap button: first tap asks "Sure?", second tap within 4 seconds runs onConfirm.
// Safer than window.confirm() and works everywhere (including mobile and embedded previews).
export default function ConfirmButton({ label, confirmLabel = "Tap again to confirm", onConfirm, className = "" }) {
  const [armed, setArmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const timer = useRef(null);

  useEffect(() => () => clearTimeout(timer.current), []);

  const handleClick = async () => {
    if (!armed) {
      setArmed(true);
      timer.current = setTimeout(() => setArmed(false), 4000);
      return;
    }
    clearTimeout(timer.current);
    setBusy(true);
    try {
      await onConfirm();
    } finally {
      setBusy(false);
      setArmed(false);
    }
  };

  return (
    <button
      type="button"
      className={`btn btn-sm ${armed ? "btn-danger" : "btn-outline"} ${className}`}
      onClick={handleClick}
      disabled={busy}
    >
      {busy ? "Please wait…" : armed ? confirmLabel : label}
    </button>
  );
}
