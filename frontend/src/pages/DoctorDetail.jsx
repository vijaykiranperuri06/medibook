import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import api, { errorMessage } from "../api.js";
import FollowButton from "../components/FollowButton.jsx";
import Icon from "../components/Icon.jsx";
import Skeleton from "../components/Skeleton.jsx";
import { Stars } from "../components/StarRating.jsx";
import { BarList } from "../components/DashKit.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { formatDate, formatINR, formatTime, initials, toISODate } from "../utils.js";

function nextDays(count) {
  const days = [];
  const today = new Date();
  for (let i = 0; i < count; i++) {
    const d = new Date(today);
    d.setDate(today.getDate() + i);
    days.push(d);
  }
  return days;
}

// Split slots into Morning / Afternoon / Evening groups
function groupSlots(slots) {
  const groups = [
    { label: "Morning", items: [] },
    { label: "Afternoon", items: [] },
    { label: "Evening", items: [] },
  ];
  slots.forEach((s) => {
    const hour = Number(s.time.split(":")[0]);
    groups[hour < 12 ? 0 : hour < 17 ? 1 : 2].items.push(s);
  });
  return groups.filter((g) => g.items.length);
}

export default function DoctorDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const navigate = useNavigate();
  const days = useMemo(() => nextDays(14), []);

  const [doctor, setDoctor] = useState(null);
  const [error, setError] = useState("");
  const [date, setDate] = useState(toISODate(days[0]));
  const [slotData, setSlotData] = useState(null);
  const [slotsLoading, setSlotsLoading] = useState(false);
  const [time, setTime] = useState("");
  const [reason, setReason] = useState("");
  const [booking, setBooking] = useState(false);
  const [bookError, setBookError] = useState("");
  const [reviews, setReviews] = useState(null);

  useEffect(() => {
    api.get(`/doctors/${id}/`).then((r) => setDoctor(r.data)).catch((err) => setError(errorMessage(err)));
    api.get(`/doctors/${id}/reviews/`).then((r) => setReviews(r.data)).catch(() => {});
  }, [id]);

  const loadSlots = useCallback(() => {
    setSlotsLoading(true);
    setTime("");
    api
      .get(`/doctors/${id}/slots/`, { params: { date } })
      .then((r) => setSlotData(r.data))
      .catch((err) => setBookError(errorMessage(err)))
      .finally(() => setSlotsLoading(false));
  }, [id, date]);

  useEffect(() => {
    loadSlots();
  }, [loadSlots]);

  const book = async () => {
    if (!user) {
      navigate("/login", { state: { from: `/doctors/${id}` } });
      return;
    }
    if (!time) {
      setBookError("Please choose a time slot.");
      return;
    }
    setBooking(true);
    setBookError("");
    try {
      const { data: appointment } = await api.post("/appointments/", { doctor: Number(id), date, time, reason });
      const { data: payment } = await api.post("/payments/", { purpose: "appointment", object_id: appointment.id });
      navigate(`/pay/${payment.id}`);
    } catch (err) {
      setBookError(errorMessage(err));
      loadSlots();
    } finally {
      setBooking(false);
    }
  };

  if (error) return <div className="container page"><div className="alert alert-error">{error}</div></div>;
  if (!doctor) return <div className="container page"><Skeleton count={1} /></div>;

  const availableCount = slotData?.slots?.filter((s) => s.available).length || 0;
  const selectedDay = days.find((d) => toISODate(d) === date);

  return (
    <div className="container page">
      <Link to="/doctors" className="back-link">
        <Icon name="arrowLeft" size={18} /> All doctors
      </Link>

      <div className="detail-layout">
        <div className="stack-gap">
          <section className="card profile-card">
            <div className="profile-head">
              <span className="avatar avatar-lg">{initials(doctor.name)}</span>
              <div className="profile-main">
                <h1>{doctor.name}</h1>
                <div className="doctor-sub">
                  <span className="pill">{doctor.specialty_name}</span>
                  <span className="small muted">{doctor.qualification}</span>
                </div>
                <div className="facts">
                  <span className="rating">
                    <Icon name="star" size={13} /> {doctor.review_count ? doctor.rating : "New"}
                  </span>
                  <span>{doctor.review_count} reviews</span>
                  <span>{doctor.experience_years} years experience</span>
                  <span>{doctor.follower_count} followers</span>
                </div>
              </div>
              <FollowButton type="doctor" id={doctor.id} initialFollowing={doctor.is_following} initialCount={doctor.follower_count} />
            </div>
          </section>

          <section className="card">
            <h3 className="card-title">About</h3>
            <p>{doctor.about || "No description yet."}</p>
          </section>

          <section className="card info-grid">
            <div>
              <span className="info-icon"><Icon name="building" size={20} /></span>
              <div>
                <div className="small muted">Clinic</div>
                <Link to={`/hospitals/${doctor.hospital}`}>{doctor.hospital_name}</Link>
                <div className="small muted">{doctor.hospital_city}</div>
              </div>
            </div>
            <div>
              <span className="info-icon"><Icon name="calendar" size={20} /></span>
              <div>
                <div className="small muted">Available on</div>
                <strong>{doctor.available_days.replace(/,/g, ", ")}</strong>
              </div>
            </div>
            <div>
              <span className="info-icon"><Icon name="clock" size={20} /></span>
              <div>
                <div className="small muted">Timings</div>
                <strong>
                  {formatTime(doctor.start_time)} – {formatTime(doctor.end_time)}
                </strong>
                <div className="small muted">{doctor.slot_minutes}-minute consultations</div>
              </div>
            </div>
          </section>

          {reviews && (
            <section className="card" id="reviews" ref={(el) => el && window.location.hash.endsWith("#reviews") && !el.dataset.scrolled && ((el.dataset.scrolled = "1"), setTimeout(() => el.scrollIntoView({ behavior: "smooth", block: "start" }), 100))}>
              <h3 className="card-title">Patient reviews</h3>
              {reviews.review_count === 0 ? (
                <p className="muted small">No reviews yet. Patients can rate this doctor after a completed consultation.</p>
              ) : (
                <>
                  <div className="reviews-summary">
                    <div className="rating-hero">
                      <strong>{reviews.rating}</strong>
                      <div>
                        <Stars value={Number(reviews.rating)} size={18} />
                        <div className="small muted">{reviews.review_count} verified reviews</div>
                        {reviews.recommend_percent != null && <div className="small text-green">{reviews.recommend_percent}% recommend</div>}
                      </div>
                    </div>
                    <BarList items={Object.entries(reviews.breakdown).sort((a, b) => b[0] - a[0]).map(([k, v]) => ({ label: `${k} ★`, value: v }))} />
                    <div className="sub-ratings">
                      <div><span>Explanation</span><strong>{reviews.averages.explanation}</strong></div>
                      <div><span>Waiting time</span><strong>{reviews.averages.wait_time}</strong></div>
                      <div><span>Facility</span><strong>{reviews.averages.facility}</strong></div>
                    </div>
                  </div>
                  <ul className="review-list">
                    {reviews.reviews.map((r) => (
                      <li key={r.id}>
                        <div className="review-top">
                          <span className="avatar avatar-xs">{initials(r.patient_name)}</span>
                          <strong className="small">{r.patient_name}</strong>
                          <Stars value={r.rating} size={13} />
                          <span className="small muted">{formatDate(r.created_at)}</span>
                        </div>
                        {r.comment && <p className="small">{r.comment}</p>}
                        {r.would_recommend && <span className="small text-green"><Icon name="thumb" size={13} /> Recommends this doctor</span>}
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </section>
          )}
        </div>

        <aside className="card booking-card">
          <div className="booking-head">
            <h3>Book a visit</h3>
            <div className="fee-tag">{formatINR(doctor.consultation_fee)}</div>
          </div>

          <div className="step-label">
            <span className="step-num">1</span> Choose a date
          </div>
          <div className="date-strip">
            {days.map((d) => {
              const iso = toISODate(d);
              return (
                <button key={iso} type="button" className={`date-chip ${iso === date ? "selected" : ""}`} onClick={() => setDate(iso)}>
                  <span className="dc-day">{d.toLocaleDateString("en-IN", { weekday: "short" })}</span>
                  <strong>{d.getDate()}</strong>
                  <span className="dc-month">{d.toLocaleDateString("en-IN", { month: "short" })}</span>
                </button>
              );
            })}
          </div>

          <div className="step-label">
            <span className="step-num">2</span> Choose a time
            {slotData?.works_on_day && !slotsLoading && <span className="muted small"> · {availableCount} free</span>}
          </div>
          {slotsLoading ? (
            <div className="slot-grid">
              {Array.from({ length: 6 }).map((_, i) => (
                <div key={i} className="sk sk-slot" />
              ))}
            </div>
          ) : !slotData ? null : !slotData.works_on_day ? (
            <div className="note">
              <Icon name="info" size={18} /> Not available on{" "}
              {selectedDay?.toLocaleDateString("en-IN", { weekday: "long" })}. Try another date.
            </div>
          ) : availableCount === 0 ? (
            <div className="note">
              <Icon name="info" size={18} /> Fully booked on this day. Try another date.
            </div>
          ) : (
            groupSlots(slotData.slots).map((g) => (
              <div key={g.label} className="slot-group">
                <div className="slot-group-label">{g.label}</div>
                <div className="slot-grid">
                  {g.items.map((s) => (
                    <button
                      key={s.time}
                      type="button"
                      disabled={!s.available}
                      className={`slot ${time === s.time ? "selected" : ""}`}
                      onClick={() => setTime(s.time)}
                    >
                      {formatTime(s.time)}
                    </button>
                  ))}
                </div>
              </div>
            ))
          )}

          <div className="step-label">
            <span className="step-num">3</span> Reason for visit <span className="muted small">(optional)</span>
          </div>
          <textarea id="reason" rows={2} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g. fever for 3 days" />

          {time && (
            <div className="summary-line">
              <Icon name="calendar" size={16} />
              {selectedDay?.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" })} at {formatTime(time)}
            </div>
          )}
          {bookError && <div className="alert alert-error">{bookError}</div>}
          <button className="btn btn-primary btn-block btn-lg" onClick={book} disabled={booking}>
            {booking ? "Booking…" : `Book & pay ${formatINR(doctor.consultation_fee)}`}
          </button>
          {!user && <p className="small muted center">You'll be asked to log in first.</p>}
        </aside>
      </div>
    </div>
  );
}
