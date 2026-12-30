import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api, { errorMessage } from "../api.js";
import ConfirmButton from "../components/ConfirmButton.jsx";
import Icon from "../components/Icon.jsx";
import Skeleton from "../components/Skeleton.jsx";
import { Stars } from "../components/StarRating.jsx";
import { useToast } from "../components/Toast.jsx";
import { STATUS_LABELS, formatINR, formatTime, initials, toISODate } from "../utils.js";

export default function MyAppointments() {
  const navigate = useNavigate();
  const toast = useToast();
  const [appointments, setAppointments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("upcoming");

  const load = useCallback(() => {
    api
      .get("/appointments/")
      .then((r) => setAppointments(r.data))
      .catch((err) => setError(errorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const cancel = async (appointment) => {
    try {
      await api.post(`/appointments/${appointment.id}/cancel/`);
      toast("Appointment cancelled");
      load();
    } catch (err) {
      toast(errorMessage(err), "error");
    }
  };

  const payNow = async (appointment) => {
    try {
      const { data } = await api.post("/payments/", { purpose: "appointment", object_id: appointment.id });
      navigate(`/pay/${data.id}`);
    } catch (err) {
      toast(errorMessage(err), "error");
    }
  };

  const today = toISODate(new Date());
  const isUpcoming = (a) => ["pending_payment", "confirmed"].includes(a.status) && a.date >= today;
  const upcoming = appointments.filter(isUpcoming).sort((x, y) => (x.date + x.time).localeCompare(y.date + y.time));
  const past = appointments.filter((a) => !isUpcoming(a));
  const shown = tab === "upcoming" ? upcoming : past;

  return (
    <div className="container page">
      <div className="page-head">
        <h1>My appointments</h1>
        <Link to="/doctors" className="btn btn-primary btn-sm">
          <Icon name="plus" size={16} /> New booking
        </Link>
      </div>

      <div className="segmented">
        <button className={tab === "upcoming" ? "active" : ""} onClick={() => setTab("upcoming")}>
          Upcoming <span className="seg-count">{upcoming.length}</span>
        </button>
        <button className={tab === "past" ? "active" : ""} onClick={() => setTab("past")}>
          Past & cancelled <span className="seg-count">{past.length}</span>
        </button>
      </div>

      {loading ? (
        <Skeleton count={2} />
      ) : error ? (
        <div className="alert alert-error">{error}</div>
      ) : shown.length === 0 ? (
        <div className="empty">
          <Icon name="calendar" size={28} />
          <p>No {tab === "upcoming" ? "upcoming" : "past"} appointments.</p>
          <Link to="/doctors" className="btn btn-outline btn-sm">
            Find a doctor
          </Link>
        </div>
      ) : (
        <div className="list">
          {shown.map((a) => {
            const d = new Date(`${a.date}T00:00:00`);
            return (
              <article key={a.id} className={`card booking-row ${a.status === "cancelled" ? "dimmed" : ""}`}>
                <div className="date-badge">
                  <span className="db-month">{d.toLocaleDateString("en-IN", { month: "short" })}</span>
                  <strong>{d.getDate()}</strong>
                  <span className="db-day">{d.toLocaleDateString("en-IN", { weekday: "short" })}</span>
                </div>
                <div className="booking-info">
                  <div className="doctor-title">
                    <span className="avatar avatar-xs">{initials(a.doctor_name)}</span>
                    <Link to={`/doctors/${a.doctor}`} className="doctor-name">
                      {a.doctor_name}
                    </Link>
                    <span className={`status status-${a.status}`}>{STATUS_LABELS[a.status] || a.status}</span>
                  </div>
                  <div className="small muted">{a.specialty_name}</div>
                  <div className="info-line">
                    <Icon name="clock" size={16} /> {formatTime(a.time)}
                    <span className="muted">· {formatINR(a.fee)}</span>
                  </div>
                  <div className="info-line muted">
                    <Icon name="pin" size={16} /> {a.hospital_name}, {a.hospital_city}
                  </div>
                  {a.reason && <div className="small muted">Reason: {a.reason}</div>}
                  {a.status === "completed" && a.diagnosis && (
                    <details className="rx-item inline">
                      <summary>
                        <span><Icon name="file" size={15} /> Diagnosis & prescription</span>
                        <Icon name="chevron" size={16} className="rx-chev" />
                      </summary>
                      <p className="small"><strong>{a.diagnosis}</strong></p>
                      {a.prescription && <pre className="rx-text">{a.prescription}</pre>}
                      {a.doctor_notes && <p className="small"><strong>Advice:</strong> {a.doctor_notes}</p>}
                      <Link to={`/appointments/${a.id}/prescription`} className="btn btn-outline btn-xs rx-open">
                        <Icon name="printer" size={14} /> View / download e-prescription
                      </Link>
                    </details>
                  )}
                  {a.review && (
                    <div className="small reviewed">
                      <Stars value={a.review.rating} size={13} /> You rated this visit
                    </div>
                  )}
                </div>
                {a.can_review && (
                  <div className="booking-actions">
                    <Link to={`/appointments/${a.id}/feedback`} className="btn btn-primary btn-sm">
                      <Icon name="star" size={15} /> Rate visit
                    </Link>
                  </div>
                )}
                {isUpcoming(a) && (
                  <div className="booking-actions">
                    {a.status === "pending_payment" && (
                      <button className="btn btn-primary btn-sm" onClick={() => payNow(a)}>
                        Pay now
                      </button>
                    )}
                    <ConfirmButton label="Cancel" confirmLabel="Tap to confirm" onConfirm={() => cancel(a)} />
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}
