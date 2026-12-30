import { useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../api.js";
import Icon from "../components/Icon.jsx";
import { useToast } from "../components/Toast.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { ROLE_HOME, ROLE_LABELS, initials } from "../utils.js";

export default function Profile() {
  const { user, setUser } = useAuth();
  const toast = useToast();
  const [form, setForm] = useState({
    first_name: user.first_name || "",
    last_name: user.last_name || "",
    email: user.email || "",
    phone: user.phone || "",
    address: user.address || "",
    date_of_birth: user.date_of_birth || "",
  });
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const update = (e) => setForm({ ...form, [e.target.name]: e.target.value });
  const fullName = `${user.first_name || ""} ${user.last_name || ""}`.trim();

  const onSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      const payload = { ...form, date_of_birth: form.date_of_birth || null };
      const { data } = await api.patch("/auth/me/", payload);
      setUser(data);
      toast("Profile saved");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="container page">
      <div className="profile-layout">
        <aside className="card profile-side">
          <span className="avatar avatar-lg">{initials(fullName || user.username)}</span>
          <strong>{fullName || user.username}</strong>
          <span className="small muted">@{user.username}</span>
          <span className={`role-badge role-${user.role}`}>{ROLE_LABELS[user.role]}</span>
          <nav className="side-links">
            {user.role === "patient" ? (
              <>
                <Link to="/health-profile"><Icon name="clipboard" size={18} /> Health profile</Link>
                <Link to="/appointments"><Icon name="calendar" size={18} /> My appointments</Link>
                <Link to="/orders"><Icon name="bag" size={18} /> My orders</Link>
                <Link to="/following"><Icon name="heart" size={18} /> Following</Link>
              </>
            ) : (
              <Link to={ROLE_HOME[user.role]}><Icon name="activity" size={18} /> My dashboard</Link>
            )}
          </nav>
        </aside>

        <section className="card">
          <h1 className="card-h1">Profile settings</h1>
          <p className="muted">Used to pre-fill bookings and deliveries.</p>
          <form className="form" onSubmit={onSubmit}>
            <div className="form-row">
              <div>
                <label htmlFor="first_name">First name</label>
                <input id="first_name" name="first_name" value={form.first_name} onChange={update} />
              </div>
              <div>
                <label htmlFor="last_name">Last name</label>
                <input id="last_name" name="last_name" value={form.last_name} onChange={update} />
              </div>
            </div>
            <label htmlFor="email">Email</label>
            <input id="email" name="email" type="email" value={form.email} onChange={update} />
            <div className="form-row">
              <div>
                <label htmlFor="phone">Mobile number</label>
                <input id="phone" name="phone" value={form.phone} onChange={update} inputMode="numeric" />
              </div>
              <div>
                <label htmlFor="date_of_birth">Date of birth</label>
                <input id="date_of_birth" name="date_of_birth" type="date" value={form.date_of_birth} onChange={update} />
              </div>
            </div>
            <label htmlFor="address">Default delivery address</label>
            <textarea id="address" name="address" rows={3} value={form.address} onChange={update} />

            {error && <div className="alert alert-error">{error}</div>}
            <div className="form-actions">
              <button className="btn btn-primary" disabled={saving}>
                {saving ? "Saving…" : "Save changes"}
              </button>
            </div>
          </form>
        </section>
      </div>
    </div>
  );
}
