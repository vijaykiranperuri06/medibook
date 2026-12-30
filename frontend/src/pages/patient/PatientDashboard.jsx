import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../../api.js";
import { ConditionChips, DashHeader, Panel, StatCard, StatGrid } from "../../components/DashKit.jsx";
import Icon from "../../components/Icon.jsx";
import Skeleton from "../../components/Skeleton.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import { STATUS_LABELS, formatDate, formatINR, formatTime, greeting } from "../../utils.js";

export default function PatientDashboard() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/patient/dashboard/").then((r) => setData(r.data)).catch((err) => setError(errorMessage(err)));
  }, []);

  if (error) return <div className="container page"><div className="alert alert-error">{error}</div></div>;
  if (!data) return <div className="container page"><Skeleton count={3} /></div>;

  const { stats, health } = data;
  const next = data.next_appointment;

  return (
    <div className="container page">
      <DashHeader
        eyebrow="Patient dashboard"
        title={`${greeting()}, ${user.first_name || user.username}`}
        subtitle="Your appointments, prescriptions and health details in one place."
      >
        <Link to="/doctors" className="btn btn-primary">
          <Icon name="calendar" size={18} /> Book appointment
        </Link>
        <Link to="/medicines" className="btn btn-outline">
          <Icon name="pill" size={18} /> Order medicines
        </Link>
      </DashHeader>

      {health.completeness < 100 && (
        <Link to="/health-profile" className="profile-banner">
          <span className="pb-icon">
            <Icon name="clipboard" size={22} />
          </span>
          <div className="pb-text">
            <strong>Complete your health profile</strong>
            <span>Doctors see your conditions, allergies and medicines before your visit.</span>
            <div className="bar">
              <div style={{ width: `${health.completeness}%` }} />
            </div>
          </div>
          <span className="pb-pct">{health.completeness}%</span>
          <Icon name="chevronRight" size={20} />
        </Link>
      )}

      <StatGrid>
        <StatCard icon="calendar" label="Upcoming visits" value={stats.upcoming} />
        <StatCard icon="check" label="Completed visits" value={stats.completed_visits} tone="green" />
        <StatCard icon="package" label="Active orders" value={stats.active_orders} tone="blue" />
        <StatCard icon="star" label="Feedback pending" value={stats.pending_feedback} tone="amber" />
      </StatGrid>

      <div className="dash-grid">
        <div className="stack-gap">
          <Panel title="Next appointment" action={<Link to="/appointments" className="see-all">All <Icon name="chevronRight" size={16} /></Link>}>
            {next ? (
              <div className="next-appt">
                <div className="date-badge">
                  <span className="db-month">{new Date(`${next.date}T00:00:00`).toLocaleDateString("en-IN", { month: "short" })}</span>
                  <strong>{new Date(`${next.date}T00:00:00`).getDate()}</strong>
                  <span className="db-day">{new Date(`${next.date}T00:00:00`).toLocaleDateString("en-IN", { weekday: "short" })}</span>
                </div>
                <div className="booking-info">
                  <div className="doctor-title">
                    <Link to={`/doctors/${next.doctor}`} className="doctor-name">{next.doctor_name}</Link>
                    <span className={`status status-${next.status}`}>{STATUS_LABELS[next.status]}</span>
                  </div>
                  <div className="small muted">{next.specialty_name}</div>
                  <div className="info-line"><Icon name="clock" size={16} /> {formatTime(next.time)} · {formatDate(next.date)}</div>
                  <div className="info-line muted"><Icon name="pin" size={16} /> {next.hospital_name}, {next.hospital_city}</div>
                </div>
              </div>
            ) : (
              <div className="empty slim">
                <p>No upcoming appointments.</p>
                <Link to="/doctors" className="btn btn-outline btn-sm">Find a doctor</Link>
              </div>
            )}
          </Panel>

          {data.pending_feedback.length > 0 && (
            <Panel title="How was your visit?" className="panel-highlight">
              <p className="small muted">Your feedback helps other patients and updates the doctor's rating.</p>
              <div className="feedback-list">
                {data.pending_feedback.map((a) => (
                  <div key={a.id} className="feedback-item">
                    <div>
                      <strong>{a.doctor_name}</strong>
                      <div className="small muted">{a.specialty_name} · {formatDate(a.date)}</div>
                    </div>
                    <Link to={`/appointments/${a.id}/feedback`} className="btn btn-primary btn-sm">
                      <Icon name="star" size={15} /> Rate visit
                    </Link>
                  </div>
                ))}
              </div>
            </Panel>
          )}

          <Panel title="Recent prescriptions">
            {data.recent_prescriptions.length === 0 ? (
              <p className="muted small">Prescriptions from your doctors will appear here after each consultation.</p>
            ) : (
              <div className="rx-list">
                {data.recent_prescriptions.map((a) => (
                  <details key={a.id} className="rx-item">
                    <summary>
                      <div>
                        <strong>{a.diagnosis || "Consultation"}</strong>
                        <div className="small muted">{a.doctor_name} · {formatDate(a.date)}</div>
                      </div>
                      <Icon name="chevron" size={18} className="rx-chev" />
                    </summary>
                    <pre className="rx-text">{a.prescription}</pre>
                    {a.doctor_notes && <p className="small"><strong>Advice:</strong> {a.doctor_notes}</p>}
                    <Link to={`/appointments/${a.id}/prescription`} className="btn btn-outline btn-xs rx-open">
                      <Icon name="printer" size={14} /> View / download e-prescription
                    </Link>
                  </details>
                ))}
              </div>
            )}
          </Panel>
        </div>

        <div className="stack-gap">
          <Panel title="Health summary" action={<Link to="/health-profile" className="see-all">Edit <Icon name="chevronRight" size={16} /></Link>}>
            <div className="vitals">
              <div><span>Blood group</span><strong>{health.blood_group || "—"}</strong></div>
              <div><span>BMI</span><strong>{health.bmi ?? "—"}</strong></div>
              <div><span>Profile</span><strong>{health.completeness}%</strong></div>
            </div>
            <div className="small muted label-sm">Pre-existing conditions</div>
            <ConditionChips conditions={health.conditions} allergies={health.allergies} />
          </Panel>

          <Panel title="Recent orders" action={<Link to="/orders" className="see-all">All <Icon name="chevronRight" size={16} /></Link>}>
            {data.recent_orders.length === 0 ? (
              <p className="muted small">No orders yet.</p>
            ) : (
              <ul className="simple-list">
                {data.recent_orders.map((o) => (
                  <li key={o.id}>
                    <div>
                      <strong>Order #{o.id}</strong>
                      <div className="small muted">{o.items.length} item{o.items.length !== 1 ? "s" : ""} · {formatINR(o.total)}</div>
                    </div>
                    <span className={`status status-${o.status}`}>{STATUS_LABELS[o.status]}</span>
                  </li>
                ))}
              </ul>
            )}
          </Panel>
        </div>
      </div>
    </div>
  );
}
