import { Link } from "react-router-dom";
import { availabilityLabel, formatINR, initials } from "../utils.js";
import FollowButton from "./FollowButton.jsx";
import Icon from "./Icon.jsx";

export default function DoctorCard({ doctor }) {
  const avail = availabilityLabel(doctor.next_available);
  return (
    <article className="card doctor-card">
      <Link to={`/doctors/${doctor.id}`} className="avatar avatar-md" aria-hidden="true" tabIndex={-1}>
        {initials(doctor.name)}
      </Link>

      <div className="doctor-info">
        <div className="doctor-title">
          <Link to={`/doctors/${doctor.id}`} className="doctor-name">
            {doctor.name}
          </Link>
          <span className="rating">
            <Icon name="star" size={13} /> {doctor.review_count ? doctor.rating : "New"}
          </span>
          {doctor.review_count > 0 && <span className="small muted">{doctor.review_count} reviews</span>}
        </div>
        <div className="doctor-sub">
          <span className="pill">{doctor.specialty_name}</span>
          <span className="muted small">{doctor.experience_years} yrs experience</span>
        </div>
        <div className="small muted">{doctor.qualification}</div>
        <div className="info-line">
          <Icon name="building" size={16} />
          <Link to={`/hospitals/${doctor.hospital}`}>{doctor.hospital_name}</Link>
          <span className="muted">· {doctor.hospital_city}</span>
        </div>
        <div className="info-line muted">
          <Icon name="clock" size={16} />
          {doctor.available_days.replace(/,/g, ", ")}
        </div>
        <div className="doc-badges">
          {doctor.recommend_percent !== null && doctor.recommend_percent !== undefined && (
            <span className="badge-recommend" title="Patients who said they'd recommend this doctor">
              <Icon name="thumb" size={14} /> {doctor.recommend_percent}%
            </span>
          )}
          {doctor.review_count > 0 && (
            <Link to={`/doctors/${doctor.id}#reviews`} className="small link-muted">
              {doctor.review_count} patient {doctor.review_count === 1 ? "story" : "stories"}
            </Link>
          )}
          <span className={`avail avail-${avail.tone}`}>
            <span className="avail-dot" /> {avail.text}
          </span>
        </div>
      </div>

      <div className="doctor-actions">
        <div className="fee">
          <span className="fee-amount">{formatINR(doctor.consultation_fee)}</span>
          <span className="small muted">consultation fee</span>
        </div>
        <Link className="btn btn-primary" to={`/doctors/${doctor.id}`}>
          Book appointment
        </Link>
        <FollowButton
          type="doctor"
          id={doctor.id}
          initialFollowing={doctor.is_following}
          initialCount={doctor.follower_count}
        />
      </div>
    </article>
  );
}
