import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api from "../api.js";
import { HealthTipStrip, HeroSpotlight } from "../components/HeroSpotlight.jsx";
import HospitalCard from "../components/HospitalCard.jsx";
import Icon from "../components/Icon.jsx";
import { formatINR, initials } from "../utils.js";

export default function Home() {
  const navigate = useNavigate();
  const [specialties, setSpecialties] = useState([]);
  const [hospitals, setHospitals] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [cities, setCities] = useState([]);
  const [query, setQuery] = useState("");
  const [city, setCity] = useState("");

  useEffect(() => {
    api.get("/specialties/").then((r) => setSpecialties(r.data)).catch(() => {});
    api.get("/hospitals/").then((r) => setHospitals(r.data)).catch(() => {});
    api.get("/doctors/").then((r) => setDoctors(r.data)).catch(() => {});
    api.get("/hospitals/cities/").then((r) => setCities(r.data)).catch(() => {});
  }, []);

  const onSearch = (e) => {
    e.preventDefault();
    const params = new URLSearchParams();
    if (query.trim()) params.set("search", query.trim());
    if (city) params.set("city", city);
    navigate(`/doctors?${params.toString()}`);
  };

  const topDoctors = doctors.slice(1, 4);

  return (
    <>
      <section className="hero">
        <div className="container hero-grid">
          <div className="hero-copy">
            <span className="eyebrow">
              <Icon name="shield" size={16} /> Verified doctors · Secure booking
            </span>
            <h1>
              Care that fits <span className="hl">your schedule</span>.
            </h1>
            <p className="lead">
              Book a consultation in under a minute, compare hospitals near you, and get medicines delivered to your door.
            </p>

            <form className="search-bar" onSubmit={onSearch}>
              <label className="search-city">
                <Icon name="pin" size={18} />
                <select value={city} onChange={(e) => setCity(e.target.value)} aria-label="City">
                  <option value="">All cities</option>
                  {cities.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </label>
              <label className="search-query">
                <Icon name="search" size={18} />
                <input
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Doctor, speciality or hospital"
                  aria-label="Search"
                />
              </label>
              <button className="btn btn-primary">Search</button>
            </form>

            <div className="popular">
              <span className="muted small">Popular:</span>
              {specialties.slice(0, 4).map((s) => (
                <Link key={s.id} to={`/doctors?specialty=${s.id}`} className="chip chip-link">
                  {s.name}
                </Link>
              ))}
            </div>

            <div className="stats">
              <div>
                <strong>{doctors.length || "–"}</strong>
                <span>Doctors</span>
              </div>
              <div>
                <strong>{hospitals.length || "–"}</strong>
                <span>Hospitals</span>
              </div>
              <div>
                <strong>{cities.length || "–"}</strong>
                <span>Cities</span>
              </div>
            </div>
          </div>

          <div className="hero-visual">
            <HeroSpotlight />
            <HealthTipStrip />
          </div>
        </div>
      </section>

      <div className="container">
        <section className="services">
          {[
            { to: "/doctors", icon: "stethoscope", title: "Book a doctor", text: "Pick a specialist and a time slot that suits you." },
            { to: "/medicines", icon: "pill", title: "Order medicines", text: "Genuine medicines with discounts and fast delivery." },
            { to: "/hospitals", icon: "building", title: "Find hospitals", text: "Compare facilities, specialities and ratings." },
          ].map((s) => (
            <Link key={s.to} to={s.to} className="service-card">
              <span className="service-icon">
                <Icon name={s.icon} size={24} />
              </span>
              <div>
                <strong>{s.title}</strong>
                <p className="small muted">{s.text}</p>
              </div>
              <Icon name="chevronRight" size={20} className="service-arrow" />
            </Link>
          ))}
        </section>

        <div className="section-head">
          <h2 className="section-title">Browse by speciality</h2>
          <Link to="/doctors" className="see-all">
            All doctors <Icon name="chevronRight" size={16} />
          </Link>
        </div>
        <div className="specialty-grid">
          {specialties.map((s) => (
            <Link key={s.id} to={`/doctors?specialty=${s.id}`} className="specialty-card">
              <span className="specialty-icon">{s.icon}</span>
              <span className="specialty-name">{s.name}</span>
              <span className="small muted">
                {s.doctor_count} doctor{s.doctor_count !== 1 ? "s" : ""}
              </span>
            </Link>
          ))}
        </div>

        {topDoctors.length > 0 && (
          <>
            <div className="section-head">
              <h2 className="section-title">Top-rated doctors</h2>
              <Link to="/doctors" className="see-all">
                See all <Icon name="chevronRight" size={16} />
              </Link>
            </div>
            <div className="mini-grid">
              {topDoctors.map((d) => (
                <Link key={d.id} to={`/doctors/${d.id}`} className="card mini-doctor">
                  <span className="avatar avatar-md">{initials(d.name)}</span>
                  <div className="mini-info">
                    <strong>{d.name}</strong>
                    <span className="small muted">{d.specialty_name}</span>
                    <span className="small">
                      <span className="rating">
                        <Icon name="star" size={12} /> {d.rating}
                      </span>{" "}
                      <span className="muted">{formatINR(d.consultation_fee)}</span>
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          </>
        )}

        <div className="section-head">
          <h2 className="section-title">Hospitals near you</h2>
          <Link to="/hospitals" className="see-all">
            View all <Icon name="chevronRight" size={16} />
          </Link>
        </div>
        <div className="card-grid">
          {hospitals.slice(0, 3).map((h) => (
            <HospitalCard key={h.id} hospital={h} />
          ))}
        </div>

        <section className="cta-band">
          <div>
            <h2>Running low on regular medicines?</h2>
            <p>Reorder in a few taps. Free delivery on orders above ₹499.</p>
          </div>
          <Link to="/medicines" className="btn btn-light">
            Shop pharmacy
          </Link>
        </section>
      </div>
    </>
  );
}
