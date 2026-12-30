import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api, { errorMessage } from "../../api.js";
import Icon from "../../components/Icon.jsx";
import Skeleton from "../../components/Skeleton.jsx";
import StarRating, { Stars } from "../../components/StarRating.jsx";
import { formatDate, initials } from "../../utils.js";

const QUESTIONS = [
  { key: "explanation_rating", label: "Did the doctor explain things clearly?" },
  { key: "wait_time_rating", label: "How was the waiting time?" },
  { key: "facility_rating", label: "Clinic staff & facility" },
];
const QUICK_TAGS = ["Patient & caring", "Clear explanation", "On time", "Effective treatment", "Clean clinic", "Long wait"];

export default function Feedback() {
  const { id } = useParams();
  const [appt, setAppt] = useState(null);
  const [doctor, setDoctor] = useState(null);
  const [form, setForm] = useState({ rating: 0, explanation_rating: 0, wait_time_rating: 0, facility_rating: 0, would_recommend: null, comment: "" });
  const [tags, setTags] = useState([]);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api.get(`/appointments/${id}/`).then((r) => setAppt(r.data)).catch((err) => setError(errorMessage(err)));
  }, [id]);

  const set = (key, value) => setForm((f) => ({ ...f, [key]: value }));
  const toggleTag = (t) => setTags((list) => (list.includes(t) ? list.filter((x) => x !== t) : [...list, t]));

  const missing = !form.rating || QUESTIONS.some((q) => !form[q.key]) || form.would_recommend === null;

  const submit = async (e) => {
    e.preventDefault();
    if (missing) {
      setError("Please answer all the rating questions.");
      return;
    }
    setSubmitting(true);
    setError("");
    try {
      const comment = [tags.join(", "), form.comment.trim()].filter(Boolean).join(". ");
      const { data } = await api.post(`/appointments/${id}/review/`, { ...form, comment });
      setAppt(data);
      const { data: doc } = await api.get(`/doctors/${data.doctor}/`);
      setDoctor(doc);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  if (error && !appt) return <div className="container page narrow"><div className="alert alert-error">{error}</div></div>;
  if (!appt) return <div className="container page narrow"><Skeleton count={1} /></div>;

  // Already reviewed -> thank-you screen
  if (appt.review) {
    return (
      <div className="container page narrow">
        <div className="card result-card">
          <div className="success-ring"><Icon name="check" size={36} stroke={2.6} /></div>
          <h2>Thanks for your feedback!</h2>
          <p className="muted">You rated your visit with {appt.doctor_name}</p>
          <div className="big-stars"><Stars value={appt.review.rating} size={28} /></div>
          {doctor && (
            <p className="small muted">
              {doctor.name}'s rating is now <strong>★ {doctor.rating}</strong> from {doctor.review_count} reviews.
            </p>
          )}
          <div className="result-actions">
            <Link to="/dashboard" className="btn btn-primary">Back to dashboard</Link>
            <Link to={`/doctors/${appt.doctor}`} className="btn btn-ghost">View doctor profile</Link>
          </div>
        </div>
      </div>
    );
  }

  if (appt.status !== "completed") {
    return (
      <div className="container page narrow">
        <div className="card empty-state">
          <h2>Feedback opens after your visit</h2>
          <p className="muted">You can rate this consultation once the doctor marks it as completed.</p>
          <Link to="/appointments" className="btn btn-primary">My appointments</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="container page narrow">
      <Link to="/dashboard" className="back-link"><Icon name="arrowLeft" size={18} /> Dashboard</Link>
      <form className="card feedback-card" onSubmit={submit}>
        <div className="fb-head">
          <span className="avatar avatar-md">{initials(appt.doctor_name)}</span>
          <div>
            <div className="small muted">Rate your consultation</div>
            <h2>{appt.doctor_name}</h2>
            <div className="small muted">{appt.specialty_name} · {formatDate(appt.date)} · {appt.hospital_name}</div>
          </div>
        </div>

        <div className="fb-overall">
          <StarRating label="Overall experience" value={form.rating} onChange={(v) => set("rating", v)} size={38} />
        </div>

        {QUESTIONS.map((q) => (
          <StarRating key={q.key} label={q.label} value={form[q.key]} onChange={(v) => set(q.key, v)} size={26} />
        ))}

        <div className="star-input">
          <div className="star-input-label">Would you recommend this doctor to friends & family?</div>
          <div className="seg-group">
            <button type="button" className={form.would_recommend === true ? "active yes" : ""} onClick={() => set("would_recommend", true)}>
              <Icon name="thumb" size={16} /> Yes
            </button>
            <button type="button" className={form.would_recommend === false ? "active no" : ""} onClick={() => set("would_recommend", false)}>
              No
            </button>
          </div>
        </div>

        <div className="star-input">
          <div className="star-input-label">What stood out? <span className="muted small">(optional)</span></div>
          <div className="chips">
            {QUICK_TAGS.map((t) => (
              <button type="button" key={t} className={`chip chip-btn ${tags.includes(t) ? "active" : ""}`} onClick={() => toggleTag(t)}>
                {t}
              </button>
            ))}
          </div>
          <textarea rows={3} value={form.comment} onChange={(e) => set("comment", e.target.value)} maxLength={1000} placeholder="Tell other patients about your experience" />
        </div>

        <p className="small muted">Your review is shown with your first name and last initial only.</p>
        {error && <div className="alert alert-error">{error}</div>}
        <button className="btn btn-primary btn-block btn-lg" disabled={submitting}>
          {submitting ? "Submitting…" : "Submit feedback"}
        </button>
      </form>
    </div>
  );
}
