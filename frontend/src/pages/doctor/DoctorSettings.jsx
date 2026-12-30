import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../../api.js";
import { DashHeader } from "../../components/DashKit.jsx";
import Icon from "../../components/Icon.jsx";
import Skeleton from "../../components/Skeleton.jsx";
import { useToast } from "../../components/Toast.jsx";

const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

export default function DoctorSettings() {
  const toast = useToast();
  const [form, setForm] = useState(null);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.get("/doctor/settings/").then((r) => setForm(r.data)).catch((err) => setError(errorMessage(err)));
  }, []);

  const set = (e) => setForm({ ...form, [e.target.name]: e.target.value });
  const days = form ? form.available_days.split(",").filter(Boolean) : [];
  const toggleDay = (d) => {
    const next = days.includes(d) ? days.filter((x) => x !== d) : [...days, d];
    setForm({ ...form, available_days: DAYS.filter((x) => next.includes(x)).join(",") });
  };

  const save = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      const { data } = await api.patch("/doctor/settings/", { ...form, slot_minutes: Number(form.slot_minutes) });
      setForm(data);
      toast("Availability updated. Patients will see the new slots right away.");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  if (error && !form) return <div className="container page"><div className="alert alert-error">{error}</div></div>;
  if (!form) return <div className="container page"><Skeleton count={2} /></div>;

  return (
    <div className="container page narrow-wide">
      <DashHeader eyebrow="Doctor" title="Availability & fee" subtitle="Controls the time slots patients can book.">
        <Link to="/doctor" className="btn btn-ghost"><Icon name="arrowLeft" size={18} /> Dashboard</Link>
      </DashHeader>
      <form className="card form-section" onSubmit={save}>
        <div className="form">
          <label>Working days</label>
          <div className="seg-group wrap">
            {DAYS.map((d) => (
              <button type="button" key={d} className={days.includes(d) ? "active" : ""} onClick={() => toggleDay(d)}>
                {d}
              </button>
            ))}
          </div>
          <div className="form-row three">
            <div>
              <label htmlFor="start_time">Start time</label>
              <input id="start_time" name="start_time" type="time" value={form.start_time} onChange={set} />
            </div>
            <div>
              <label htmlFor="end_time">End time</label>
              <input id="end_time" name="end_time" type="time" value={form.end_time} onChange={set} />
            </div>
            <div>
              <label htmlFor="slot_minutes">Slot length</label>
              <select id="slot_minutes" name="slot_minutes" value={form.slot_minutes} onChange={set}>
                {[10, 15, 20, 30, 45, 60].map((m) => (
                  <option key={m} value={m}>{m} minutes</option>
                ))}
              </select>
            </div>
          </div>
          <div className="form-row">
            <div>
              <label htmlFor="consultation_fee">Consultation fee (₹)</label>
              <input id="consultation_fee" name="consultation_fee" type="number" min="0" step="50" value={form.consultation_fee} onChange={set} />
            </div>
            <div>
              <label htmlFor="qualification">Qualification</label>
              <input id="qualification" name="qualification" value={form.qualification} onChange={set} />
            </div>
          </div>
          <label htmlFor="about">About you</label>
          <textarea id="about" name="about" rows={4} value={form.about} onChange={set} />
        </div>
        {error && <div className="alert alert-error">{error}</div>}
        <div className="form-actions">
          <button className="btn btn-primary" disabled={saving}>{saving ? "Saving…" : "Save changes"}</button>
        </div>
      </form>
    </div>
  );
}
