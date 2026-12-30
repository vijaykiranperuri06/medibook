import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { errorMessage } from "../api.js";
import AuthAside from "../components/AuthAside.jsx";
import Icon from "../components/Icon.jsx";
import PasswordInput from "../components/PasswordInput.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { ROLE_HOME } from "../utils.js";

// Created by `python manage.py seed_data`
const DEMO_ACCOUNTS = [
  { role: "Patient", icon: "user", username: "demo", password: "Demo@12345", hint: "Bookings, health profile, feedback" },
  { role: "Doctor", icon: "stethoscope", username: "dr.vikram", password: "Doctor@123", hint: "Today's patients, consultations" },
  { role: "Hospital", icon: "building", username: "carewell.admin", password: "Hospital@123", hint: "Doctors, bookings, revenue" },
  { role: "Pharmacy", icon: "pill", username: "pharmacy", password: "Pharmacy@123", hint: "Orders to pack, inventory" },
  { role: "Admin", icon: "activity", username: "admin", password: "Admin@123", hint: "Whole-platform overview" },
];

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const doLogin = async (u, p) => {
    setError("");
    setLoading(true);
    try {
      const user = await login(u.trim(), p);
      const from = location.state?.from;
      // Patients go back to where they were (e.g. a booking); staff go to their dashboard
      navigate(user?.role === "patient" && from ? from : ROLE_HOME[user?.role] || "/", { replace: true });
    } catch (err) {
      setError(err.response?.status === 401 ? "Wrong username or password." : errorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const onSubmit = (e) => {
    e.preventDefault();
    doLogin(username, password);
  };

  const useDemo = (acc) => {
    setUsername(acc.username);
    setPassword(acc.password);
    doLogin(acc.username, acc.password);
  };

  return (
    <div className="auth-page">
      <div className="auth-shell">
        <AuthAside />
        <div className="auth-form">
          <h1>Welcome back</h1>
          <p className="muted">Log in to your MediBook account.</p>
          <form onSubmit={onSubmit} className="form">
            <label htmlFor="username">Username</label>
            <input id="username" value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required autoFocus />

            <label htmlFor="password">Password</label>
            <PasswordInput id="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />

            {error && <div className="alert alert-error">{error}</div>}
            <button className="btn btn-primary btn-block btn-lg" disabled={loading}>
              {loading ? "Logging in…" : "Log in"}
            </button>
          </form>

          <div className="demo-accounts">
            <div className="demo-title">
              <strong>Demo accounts</strong>
              <span className="small muted">Tap one to log in instantly</span>
            </div>
            <div className="demo-grid">
              {DEMO_ACCOUNTS.map((acc) => (
                <button key={acc.username} type="button" className="demo-account" onClick={() => useDemo(acc)} disabled={loading}>
                  <span className="demo-icon">
                    <Icon name={acc.icon} size={18} />
                  </span>
                  <span className="demo-text">
                    <strong>{acc.role}</strong>
                    <code>{acc.username}</code>
                  </span>
                </button>
              ))}
            </div>
          </div>

          <p className="small muted center">
            New patient?{" "}
            <Link to="/register" state={location.state}>
              Create an account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
