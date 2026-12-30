import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../../api.js";
import { BarList, ConditionChips, DashHeader, Panel, StatCard, StatGrid } from "../../components/DashKit.jsx";
import Icon from "../../components/Icon.jsx";
import Skeleton from "../../components/Skeleton.jsx";
import { Stars } from "../../components/StarRating.jsx";
import { STATUS_LABELS, formatDate, formatINR, formatTime, initials } from "../../utils.js";

const TABS = [
  { key: "today", label: "Today" },
  { key: "upcoming", label: "Upcoming" },
  { key: "past", label: "Past" },
];

function AppointmentRow({ a, showDate }) {
  const p = a.patient;
  return (
    <Link to={`/doctor/appointments/${a.id}`} className="appt-row">
      <div className="appt-time">
        {showDate && <span className="small muted">{formatDate(a.date).split(",").slice(0, 2).join(",")}</span>}
        <strong>{formatTime(a.time)}</strong>
      </div>
      <span className="avatar avatar-sm">{initials(p.name)}</span>
      <div className="appt-main">
        <div className="doctor-title">
          <strong>{p.name}</strong>
          <span className="small muted">
            {[p.age && `${p.age} yrs`, p.gender, p.blood_group].filter(Boolean).join(" · ")}
          </span>
        </div>
        {a.reason && <div className="small">“{a.reason}”</div>}
        <ConditionChips conditions={p.conditions} allergies={p.allergies} empty="" />
      </div>
      <span className={`status status-${a.status}`}>{STATUS_LABELS[a.status]}</span>
      <Icon name="chevronRight" size={20} className="row-arrow" />
    </Link>
  );
}

export default function DoctorDashboard() {
  const [data, setData] = useState(null);
  const [tab, setTab] = useState("today");
  const [list, setList] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/doctor/dashboard/").then((r) => setData(r.data)).catch((err) => setError(errorMessage(err)));
  }, []);

  useEffect(() => {
    setList(null);
    api.get("/doctor/appointments/", { params: { scope: tab } }).then((r) => setList(r.data)).catch((err) => setError(errorMessage(err)));
  }, [tab]);

  if (error) return <div className="container page"><div className="alert alert-error">{error}</div></div>;
  if (!data) return <div className="container page"><Skeleton count={3} /></div>;

  const { doctor, stats } = data;
  const breakdown = Object.entries(data.rating_breakdown).sort((a, b) => b[0] - a[0]).map(([star, n]) => ({ label: `${star} ★`, value: n }));

  return (
    <div className="container page">
      <DashHeader eyebrow="Doctor dashboard" title={doctor.name} subtitle={`${doctor.specialty} · ${doctor.hospital}, ${doctor.hospital_city}`}>
        <Link to="/doctor/settings" className="btn btn-outline">
          <Icon name="settings" size={18} /> Availability & fee
        </Link>
        <Link to={`/doctors/${doctor.id}`} className="btn btn-ghost">Public profile</Link>
      </DashHeader>

      <StatGrid>
        <StatCard icon="calendar" label="Patients today" value={stats.today} />
        <StatCard icon="clock" label="Upcoming bookings" value={stats.upcoming} tone="blue" />
        <StatCard icon="check" label="Consultations done" value={stats.completed} tone="green" />
        <StatCard icon="rupee" label="Earnings this month" value={formatINR(stats.earnings_month)} tone="amber" />
        <StatCard
          icon="star"
          label={`Rating · ${doctor.review_count} reviews`}
          value={doctor.review_count ? `★ ${doctor.rating}` : "—"}
          hint={stats.recommend_percent != null ? `${stats.recommend_percent}% would recommend` : null}
          tone="green"
        />
      </StatGrid>

      <div className="dash-grid">
        <Panel
          title="Appointments"
          action={
            <div className="segmented small-seg">
              {TABS.map((t) => (
                <button key={t.key} className={tab === t.key ? "active" : ""} onClick={() => setTab(t.key)}>
                  {t.label}
                </button>
              ))}
            </div>
          }
        >
          {list === null ? (
            <Skeleton count={2} />
          ) : list.length === 0 ? (
            <div className="empty slim">
              <Icon name="calendar" size={26} />
              <p>{tab === "today" ? "No patients booked for today." : `No ${tab} appointments.`}</p>
            </div>
          ) : (
            <div className="appt-list">
              {list.map((a) => (
                <AppointmentRow key={a.id} a={a} showDate={tab !== "today"} />
              ))}
            </div>
          )}
        </Panel>

        <div className="stack-gap">
          <Panel title="Patient ratings">
            <div className="rating-hero">
              <strong>{doctor.review_count ? doctor.rating : "—"}</strong>
              <div>
                <Stars value={Number(doctor.rating)} size={18} />
                <div className="small muted">{doctor.review_count} reviews</div>
              </div>
            </div>
            <BarList items={breakdown} />
          </Panel>

          <Panel title="Latest feedback">
            {data.recent_reviews.length === 0 ? (
              <p className="muted small">No reviews yet.</p>
            ) : (
              <ul className="review-list compact">
                {data.recent_reviews.map((r) => (
                  <li key={r.id}>
                    <div className="review-top">
                      <Stars value={r.rating} size={13} />
                      <span className="small muted">{r.patient_name} · {formatDate(r.created_at)}</span>
                    </div>
                    {r.comment && <p className="small">{r.comment}</p>}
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
