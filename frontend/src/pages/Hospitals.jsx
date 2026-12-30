import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import api, { errorMessage } from "../api.js";
import HospitalCard from "../components/HospitalCard.jsx";
import Icon from "../components/Icon.jsx";
import Skeleton from "../components/Skeleton.jsx";

export default function Hospitals() {
  const [params, setParams] = useSearchParams();
  const [hospitals, setHospitals] = useState([]);
  const [cities, setCities] = useState([]);
  const [specialties, setSpecialties] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState(params.get("search") || "");

  const queryString = params.toString();
  const activeCity = params.get("city") || "";

  useEffect(() => {
    api.get("/hospitals/cities/").then((r) => setCities(r.data)).catch(() => {});
    api.get("/specialties/").then((r) => setSpecialties(r.data)).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    setError("");
    api
      .get(`/hospitals/?${queryString}`)
      .then((r) => setHospitals(r.data))
      .catch((err) => setError(errorMessage(err)))
      .finally(() => setLoading(false));
  }, [queryString]);

  const updateParam = (key, value) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    setParams(next);
  };

  return (
    <div className="container page">
      <div className="page-head">
        <div>
          <h1>Hospitals</h1>
          <p className="muted">Compare facilities, specialities and ratings across cities.</p>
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
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Hospital name or area" />
        </label>
        <label className="field-icon">
          <Icon name="stethoscope" size={18} />
          <select value={params.get("specialty") || ""} onChange={(e) => updateParam("specialty", e.target.value)}>
            <option value="">All specialities</option>
            {specialties.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>
        </label>
        <button className="btn btn-primary">Search</button>
      </form>

      <div className="chips scroll-chips">
        <button className={`chip chip-btn ${activeCity === "" ? "active" : ""}`} onClick={() => updateParam("city", "")}>
          All cities
        </button>
        {cities.map((c) => (
          <button key={c} className={`chip chip-btn ${activeCity === c ? "active" : ""}`} onClick={() => updateParam("city", c)}>
            {c}
          </button>
        ))}
      </div>

      {loading ? (
        <Skeleton count={3} />
      ) : error ? (
        <div className="alert alert-error">{error}</div>
      ) : hospitals.length === 0 ? (
        <div className="empty">
          <Icon name="building" size={28} />
          <p>No hospitals match your search.</p>
        </div>
      ) : (
        <div className="card-grid">
          {hospitals.map((h) => (
            <HospitalCard key={h.id} hospital={h} />
          ))}
        </div>
      )}
    </div>
  );
}
