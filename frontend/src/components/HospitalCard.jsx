import { Link } from "react-router-dom";
import FollowButton from "./FollowButton.jsx";
import Icon from "./Icon.jsx";

// Each hospital gets a steady soft colour picked from its name
const TINTS = ["tint-teal", "tint-blue", "tint-mint", "tint-sand", "tint-rose"];
export function tintFor(name = "") {
  let sum = 0;
  for (const ch of name) sum += ch.charCodeAt(0);
  return TINTS[sum % TINTS.length];
}

export default function HospitalCard({ hospital }) {
  return (
    <article className="card hospital-card">
      <Link to={`/hospitals/${hospital.id}`} className={`hospital-cover ${tintFor(hospital.name)}`}>
        <span className="cover-icon">
          <Icon name="building" size={26} />
        </span>
        <span className="cover-city">
          <Icon name="pin" size={14} /> {hospital.city}
        </span>
      </Link>

      <div className="hospital-body">
        <div className="doctor-title">
          <Link to={`/hospitals/${hospital.id}`} className="hospital-name">
            {hospital.name}
          </Link>
          <span className="rating">
            <Icon name="star" size={13} /> {hospital.rating}
          </span>
        </div>
        <div className="small muted clamp-1">{hospital.address}</div>

        <div className="facts">
          <span>
            <Icon name="bed" size={15} /> {hospital.beds} beds
          </span>
          <span>
            <Icon name="stethoscope" size={15} /> {hospital.doctor_count} doctor{hospital.doctor_count !== 1 ? "s" : ""}
          </span>
          {hospital.emergency_available && (
            <span className="text-red">
              <Icon name="siren" size={15} /> 24x7 emergency
            </span>
          )}
        </div>

        <div className="chips">
          {hospital.specialties.slice(0, 3).map((s) => (
            <span key={s.id} className="chip">
              {s.name}
            </span>
          ))}
          {hospital.specialties.length > 3 && <span className="chip chip-more">+{hospital.specialties.length - 3}</span>}
        </div>

        <div className="card-actions">
          <Link to={`/hospitals/${hospital.id}`} className="btn btn-primary btn-sm">
            View hospital
          </Link>
          <FollowButton
            type="hospital"
            id={hospital.id}
            initialFollowing={hospital.is_following}
            initialCount={hospital.follower_count}
          />
        </div>
      </div>
    </article>
  );
}
