import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api, { errorMessage } from "../../api.js";
import ConfirmButton from "../../components/ConfirmButton.jsx";
import { ConditionChips, Panel } from "../../components/DashKit.jsx";
import Icon from "../../components/Icon.jsx";
import Skeleton from "../../components/Skeleton.jsx";
import { Stars } from "../../components/StarRating.jsx";
import { useToast } from "../../components/Toast.jsx";
import { STATUS_LABELS, formatDate, formatTime, initials } from "../../utils.js";

const LIFESTYLE = { never: "Never", former: "Former", current: "Current", occasional: "Occasionally", regular: "Regularly" };

export default function Consultation() {
  const { id } = useParams();
  const toast = useToast();
  const [appt, setAppt] = useState(null);
  const [form, setForm] = useState({ diagnosis: "", prescription: "", doctor_notes: "" });
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.get(`/doctor/appointments/${id}/`).then((r) => setAppt(r.data)).catch((err) => setError(errorMessage(err)));
  }, [id]);

  const set = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const complete = async (e) => {
    e.preventDefault();
    if (!form.diagnosis.trim()) {
      setError("Please enter a diagnosis.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      const { data } = await api.post(`/doctor/appointments/${id}/complete/`, form);
      setAppt(data);
      toast("Consultation completed. The patient can now see the prescription.");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const noShow = async () => {
    try {
      const { data } = await api.post(`/doctor/appointments/${id}/no-show/`);
      setAppt(data);
      toast("Marked as no-show");
    } catch (err) {
      toast(errorMessage(err), "error");
    }
  };

  if (error && !appt) return <div className="container page"><div className="alert alert-error">{error}</div></div>;
  if (!appt) return <div className="container page"><Skeleton count={2} /></div>;

  const p = appt.patient;
  const hp = appt.health_profile;

  return (
    <div className="container page">
      <Link to="/doctor" className="back-link"><Icon name="arrowLeft" size={18} /> Doctor dashboard</Link>

      <section className="card patient-head">
        <span className="avatar avatar-lg">{initials(p.name)}</span>
        <div className="ph-main">
          <div className="doctor-title">
            <h1>{p.name}</h1>
            <span className={`status status-${appt.status}`}>{STATUS_LABELS[appt.status]}</span>
          </div>
          <div className="facts">
            {p.age && <span>{p.age} years</span>}
            {p.gender && <span>{p.gender}</span>}
            {p.blood_group && <span className="pill">Blood {p.blood_group}</span>}
            {p.phone && <span><Icon name="phone" size={15} /> {p.phone}</span>}
          </div>
          <div className="info-line">
            <Icon name="calendar" size={16} /> {formatDate(appt.date)} at {formatTime(appt.time)}
            {appt.payment_status && <span className={`status status-${appt.payment_status}`}>{STATUS_LABELS[appt.payment_status]}</span>}
          </div>
          {appt.reason && <div className="reason-box"><strong>Reason for visit:</strong> {appt.reason}</div>}
        </div>
      </section>

      <div className="detail-layout consult-layout">
        <div className="stack-gap">
          {hp?.allergies && (
            <div className="alert-box danger">
              <Icon name="alert" size={20} />
              <div>
                <strong>Allergy alert</strong>
                <div>{hp.allergies}</div>
              </div>
            </div>
          )}

          <Panel title="Medical history">
            {!hp ? (
              <p className="muted small">The patient hasn't filled in a health profile yet.</p>
            ) : (
              <>
                <div className="small muted label-sm">Pre-existing conditions</div>
                <ConditionChips conditions={hp.conditions} empty="None reported" />
                <div className="vitals four">
                  <div><span>Height</span><strong>{hp.height_cm ? `${hp.height_cm} cm` : "—"}</strong></div>
                  <div><span>Weight</span><strong>{hp.weight_kg ? `${hp.weight_kg} kg` : "—"}</strong></div>
                  <div><span>BMI</span><strong>{hp.bmi ?? "—"}</strong></div>
                  <div><span>Smoking / alcohol</span><strong>{LIFESTYLE[hp.smoking]} / {LIFESTYLE[hp.alcohol]}</strong></div>
                </div>
                <dl className="kv">
                  <dt>Current medicines</dt>
                  <dd><pre className="rx-text">{hp.current_medications || "None"}</pre></dd>
                  <dt>Past surgeries</dt>
                  <dd>{hp.past_surgeries || "None"}</dd>
                  <dt>Emergency contact</dt>
                  <dd>
                    {hp.emergency_contact_name
                      ? `${hp.emergency_contact_name}${hp.emergency_contact_relation ? ` (${hp.emergency_contact_relation})` : ""} · ${hp.emergency_contact_phone}`
                      : "Not provided"}
                  </dd>
                </dl>
              </>
            )}
          </Panel>

          <Panel title="Previous visits">
            {appt.previous_visits.length === 0 ? (
              <p className="muted small">No earlier consultations on MediBook.</p>
            ) : (
              <div className="rx-list">
                {appt.previous_visits.map((v) => (
                  <details key={v.id} className="rx-item">
                    <summary>
                      <div>
                        <strong>{v.diagnosis || "Consultation"}</strong>
                        <div className="small muted">{v.doctor_name} · {formatDate(v.date)}</div>
                      </div>
                      <Icon name="chevron" size={18} className="rx-chev" />
                    </summary>
                    <pre className="rx-text">{v.prescription || "No prescription recorded"}</pre>
                  </details>
                ))}
              </div>
            )}
          </Panel>
        </div>

        <aside className="card booking-card">
          {appt.status === "confirmed" ? (
            <form onSubmit={complete} className="form">
              <h3 className="card-title">Consultation notes</h3>
              <label htmlFor="diagnosis">Diagnosis *</label>
              <input id="diagnosis" name="diagnosis" value={form.diagnosis} onChange={set} placeholder="e.g. Viral fever" />
              <label htmlFor="prescription">Prescription</label>
              <textarea id="prescription" name="prescription" rows={5} value={form.prescription} onChange={set} className="mono" placeholder={"Medicine – dose – frequency – days\ne.g. Paracetamol 650 mg – 1 tab – every 6 hrs – 3 days"} />
              <label htmlFor="doctor_notes">Advice & follow-up</label>
              <textarea id="doctor_notes" name="doctor_notes" rows={3} value={form.doctor_notes} onChange={set} placeholder="Shown to the patient" />
              {error && <div className="alert alert-error">{error}</div>}
              <button className="btn btn-primary btn-block btn-lg" disabled={saving}>
                {saving ? "Saving…" : "Complete consultation"}
              </button>
              <div className="center mt-8">
                <ConfirmButton label="Mark as no-show" confirmLabel="Tap to confirm no-show" onConfirm={noShow} />
              </div>
            </form>
          ) : (
            <div>
              <h3 className="card-title">Consultation summary</h3>
              {appt.status === "completed" ? (
                <dl className="kv">
                  <dt>Diagnosis</dt>
                  <dd><strong>{appt.diagnosis}</strong></dd>
                  <dt>Prescription</dt>
                  <dd><pre className="rx-text">{appt.prescription || "—"}</pre></dd>
                  <dt>Advice</dt>
                  <dd>{appt.doctor_notes || "—"}</dd>
                </dl>
              ) : (
                <p className="muted">This appointment is {STATUS_LABELS[appt.status]?.toLowerCase()}.</p>
              )}
              {appt.review && (
                <div className="review-card">
                  <div className="small muted label-sm">Patient feedback</div>
                  <Stars value={appt.review.rating} />
                  {appt.review.comment && <p className="small">“{appt.review.comment}”</p>}
                </div>
              )}
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
