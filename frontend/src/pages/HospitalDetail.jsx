import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api, { errorMessage } from "../api.js";
import DoctorCard from "../components/DoctorCard.jsx";
import FollowButton from "../components/FollowButton.jsx";
import { tintFor } from "../components/HospitalCard.jsx";
import Icon from "../components/Icon.jsx";
import Skeleton from "../components/Skeleton.jsx";

export default function HospitalDetail() {
  const { id } = useParams();
  const [hospital, setHospital] = useState(null);
  const [error, setError] = useState("");
  const [specialtyFilter, setSpecialtyFilter] = useState("");

  useEffect(() => {
    api.get(`/hospitals/${id}/`).then((r) => setHospital(r.data)).catch((err) => setError(errorMessage(err)));
  }, [id]);

  if (error) return <div className="container page"><div className="alert alert-error">{error}</div></div>;
  if (!hospital) return <div className="container page"><Skeleton count={2} /></div>;

  const doctors = specialtyFilter ? hospital.doctors.filter((d) => String(d.specialty) === specialtyFilter) : hospital.doctors;

  return (
    <div className="container page">
      <Link to="/hospitals" className="back-link">
        <Icon name="arrowLeft" size={18} /> All hospitals
      </Link>

      <section className="card hospital-hero">
        <div className={`hospital-cover big ${tintFor(hospital.name)}`}>
          <span className="cover-icon">
            <Icon name="building" size={36} />
          </span>
        </div>
        <div className="hospital-hero-body">
          <div className="hero-title-row">
            <h1>{hospital.name}</h1>
            <FollowButton type="hospital" id={hospital.id} initialFollowing={hospital.is_following} initialCount={hospital.follower_count} />
          </div>
          <div className="info-line muted">
            <Icon name="pin" size={16} /> {hospital.address}
          </div>
          <div className="facts">
            <span className="rating">
              <Icon name="star" size={13} /> {hospital.rating}
            </span>
            <span>
              <Icon name="bed" size={15} /> {hospital.beds} beds
            </span>
            {hospital.established_year && <span>Since {hospital.established_year}</span>}
            {hospital.emergency_available && (
              <span className="text-red">
                <Icon name="siren" size={15} /> 24x7 emergency
              </span>
            )}
          </div>
          <p>{hospital.description}</p>
          <div className="contact-row">
            {hospital.phone && (
              <span>
                <Icon name="phone" size={16} /> {hospital.phone}
              </span>
            )}
            {hospital.email && (
              <span>
                <Icon name="mail" size={16} /> {hospital.email}
              </span>
            )}
          </div>
        </div>
      </section>

      <div className="section-head">
        <h2 className="section-title">Doctors ({doctors.length})</h2>
      </div>
      <div className="chips scroll-chips">
        <button className={`chip chip-btn ${specialtyFilter === "" ? "active" : ""}`} onClick={() => setSpecialtyFilter("")}>
          All
        </button>
        {hospital.specialties.map((s) => (
          <button
            key={s.id}
            className={`chip chip-btn ${specialtyFilter === String(s.id) ? "active" : ""}`}
            onClick={() => setSpecialtyFilter(String(s.id))}
          >
            {s.icon} {s.name}
          </button>
        ))}
      </div>

      {doctors.length === 0 ? (
        <div className="empty">
          <Icon name="stethoscope" size={28} />
          <p>No doctors listed for this speciality yet.</p>
        </div>
      ) : (
        <div className="list">
          {doctors.map((d) => (
            <DoctorCard key={d.id} doctor={d} />
          ))}
        </div>
      )}
    </div>
  );
}
