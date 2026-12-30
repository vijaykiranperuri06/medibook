import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { errorMessage } from "../api.js";
import AuthAside from "../components/AuthAside.jsx";
import PasswordInput from "../components/PasswordInput.jsx";
import { useAuth } from "../context/AuthContext.jsx";

const EMPTY = { username: "", email: "", first_name: "", last_name: "", phone: "", password: "", confirm: "" };

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const update = (e) => setForm({ ...form, [e.target.name]: e.target.value });
  const mismatch = form.confirm && form.password !== form.confirm;

  const onSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (form.password !== form.confirm) {
      setError("Passwords do not match.");
      return;
    }
    setLoading(true);
    try {
      const { confirm, ...payload } = form;
      await register(payload);
      navigate(location.state?.from || "/health-profile?welcome=1", { replace: true });
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-shell">
        <AuthAside />
        <div className="auth-form">
          <h1>Create your account</h1>
          <p className="muted">It takes less than a minute.</p>
          <form onSubmit={onSubmit} className="form">
            <div className="form-row">
              <div>
                <label htmlFor="first_name">First name</label>
                <input id="first_name" name="first_name" value={form.first_name} onChange={update} autoComplete="given-name" required />
              </div>
              <div>
                <label htmlFor="last_name">Last name</label>
                <input id="last_name" name="last_name" value={form.last_name} onChange={update} autoComplete="family-name" />
              </div>
            </div>

            <label htmlFor="username">Username</label>
            <input id="username" name="username" value={form.username} onChange={update} autoComplete="username" required />

            <div className="form-row">
              <div>
                <label htmlFor="email">Email</label>
                <input id="email" name="email" type="email" value={form.email} onChange={update} autoComplete="email" required />
              </div>
              <div>
                <label htmlFor="phone">Mobile number</label>
                <input id="phone" name="phone" value={form.phone} onChange={update} inputMode="numeric" placeholder="10-digit mobile" autoComplete="tel" />
              </div>
            </div>

            <div className="form-row">
              <div>
                <label htmlFor="password">Password</label>
                <PasswordInput id="password" name="password" value={form.password} onChange={update} autoComplete="new-password" required />
              </div>
              <div>
                <label htmlFor="confirm">Confirm password</label>
                <PasswordInput
                  id="confirm"
                  name="confirm"
                  value={form.confirm}
                  onChange={update}
                  autoComplete="new-password"
                  className={mismatch ? "invalid" : ""}
                  required
                />
              </div>
            </div>
            <p className={`small ${mismatch ? "text-red" : "muted"}`}>
              {mismatch ? "Passwords don't match yet." : "At least 8 characters, not too common, not only numbers."}
            </p>

            {error && <div className="alert alert-error">{error}</div>}
            <button className="btn btn-primary btn-block btn-lg" disabled={loading}>
              {loading ? "Creating account…" : "Create account"}
            </button>
          </form>
          <p className="small muted center">
            Already have an account?{" "}
            <Link to="/login" state={location.state}>
              Log in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
