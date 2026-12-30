import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import api, { errorMessage } from "../api.js";
import DoctorCard from "../components/DoctorCard.jsx";
import Icon from "../components/Icon.jsx";
import Skeleton from "../components/Skeleton.jsx";

export default function Doctors() {
  const [params, setParams] = useSearchParams();
  const [doctors, setDoctors] = useState([]);
  const [specialties, setSpecialties] = useState([]);
  const [cities, setCities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState(params.get("search") || "");

  const queryString = params.toString();
  const activeSpecialty = params.get("specialty") || "";

  useEffect(() => {
    api.get("/specialties/").then((r) => setSpecialties(r.data)).catch(() => {});
    api.get("/hospitals/cities/").then((r) => setCities(r.data)).catch(() => {});
  }, []);

  useEffect(() => {
    setSearch(params.get("search") || "");
    setLoading(true);
    setError("");
    api
      .get(`/doctors/?${queryString}`)
      .then((r) => setDoctors(r.data))
      .catch((err) => setError(errorMessage(err)))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [queryString]);

  const updateParam = (key, value) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next);
  };

  const clearAll = () => {
    setSearch("");
    setParams(new URLSearchParams());
  };

  return (
    <div className="container page">
      <div className="page-head">
        <div>
          <h1>Find a doctor</h1>
          <p className="muted">Book in-clinic consultations with trusted specialists.</p>
        </div>
      </div>

      <form
        className="toolbar"
        onSubmit={(e) => {
          e.preventDefault();
          updateParam("search", search.trim());
        }}
      >
        <label className="field-icon grow">
          <Icon name="search" size={18} />
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Doctor name, speciality or hospital" />
        </label>
        <label className="field-icon">
          <Icon name="pin" size={18} />
          <select value={params.get("city") || ""} onChange={(e) => updateParam("city", e.target.value)}>
            <option value="">All cities</option>
            {cities.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </label>
        <button className="btn btn-primary">Search</button>
      </form>

      <div className="chips scroll-chips">
        <button className={`chip chip-btn ${activeSpecialty === "" ? "active" : ""}`} onClick={() => updateParam("specialty", "")}>
          All specialities
        </button>
        {specialties.map((s) => (
          <button
            key={s.id}
            className={`chip chip-btn ${activeSpecialty === String(s.id) ? "active" : ""}`}
            onClick={() => updateParam("specialty", String(s.id))}
          >
            {s.icon} {s.name}
          </button>
        ))}
      </div>

      <div className="filter-bar">
        <span className="filter-label"><Icon name="filter" size={16} /> Filters</span>
        <button type="button" className={`chip chip-btn ${params.get("available_today") ? "active" : ""}`} onClick={() => updateParam("available_today", params.get("available_today") ? "" : "1")}>
          <span className="avail-dot green" /> Available today
        </button>
        <select className={`chip-select ${params.get("max_fee") ? "active" : ""}`} value={params.get("max_fee") || ""} onChange={(e) => updateParam("max_fee", e.target.value)} aria-label="Consultation fee">
          <option value="">Any fee</option>
          <option value="500">Up to ₹500</option>
          <option value="800">Up to ₹800</option>
          <option value="1000">Up to ₹1,000</option>
        </select>
        <select className={`chip-select ${params.get("min_experience") ? "active" : ""}`} value={params.get("min_experience") || ""} onChange={(e) => updateParam("min_experience", e.target.value)} aria-label="Experience">
          <option value="">Any experience</option>
          <option value="5">5+ years</option>
          <option value="10">10+ years</option>
          <option value="15">15+ years</option>
        </select>
        <label className="sort-by">
          <span className="muted small">Sort by</span>
          <select value={params.get("sort") || ""} onChange={(e) => updateParam("sort", e.target.value)}>
            <option value="">Relevance</option>
            <option value="rating">Rating</option>
            <option value="fee_low">Fee: low to high</option>
            <option value="fee_high">Fee: high to low</option>
            <option value="experience">Experience</option>
          </select>
        </label>
      </div>

      {loading ? (
        <Skeleton count={3} />
      ) : error ? (
        <div className="alert alert-error">{error}</div>
      ) : doctors.length === 0 ? (
        <div className="empty">
          <Icon name="search" size={28} />
          <p>No doctors match your filters.</p>
          <button className="btn btn-outline btn-sm" onClick={clearAll}>
            Clear filters
          </button>
        </div>
      ) : (
        <>
          <div className="result-bar">
            <span className="muted small">
              {doctors.length} doctor{doctors.length !== 1 ? "s" : ""} found
            </span>
            {queryString && (
              <button type="button" className="btn btn-link btn-sm" onClick={clearAll}>
                Clear filters
              </button>
            )}
          </div>
          <div className="list">
            {doctors.map((d) => (
              <DoctorCard key={d.id} doctor={d} />
            ))}
          </div>
        </>
      )}
    </div>
  );
}
