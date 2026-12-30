import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../api.js";
import DoctorCard from "../components/DoctorCard.jsx";
import HospitalCard from "../components/HospitalCard.jsx";
import Icon from "../components/Icon.jsx";
import Skeleton from "../components/Skeleton.jsx";

export default function Following() {
  const [data, setData] = useState({ doctors: [], hospitals: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("doctors");

  useEffect(() => {
    api
      .get("/follows/")
      .then((r) => setData(r.data))
      .catch((err) => setError(errorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="container page">
      <div className="page-head">
        <div>
          <h1>Following</h1>
          <p className="muted">Doctors and hospitals you follow, for quick re-booking.</p>
        </div>
      </div>

      <div className="segmented">
        <button className={tab === "doctors" ? "active" : ""} onClick={() => setTab("doctors")}>
          Doctors <span className="seg-count">{data.doctors.length}</span>
        </button>
        <button className={tab === "hospitals" ? "active" : ""} onClick={() => setTab("hospitals")}>
          Hospitals <span className="seg-count">{data.hospitals.length}</span>
        </button>
      </div>

      {loading ? (
        <Skeleton count={2} />
      ) : error ? (
        <div className="alert alert-error">{error}</div>
      ) : tab === "doctors" ? (
        data.doctors.length === 0 ? (
          <div className="empty">
            <Icon name="heart" size={28} />
            <p>You're not following any doctors yet.</p>
            <Link to="/doctors" className="btn btn-outline btn-sm">
              Find doctors
            </Link>
          </div>
        ) : (
          <div className="list">
            {data.doctors.map((d) => (
              <DoctorCard key={d.id} doctor={d} />
            ))}
          </div>
        )
      ) : data.hospitals.length === 0 ? (
        <div className="empty">
          <Icon name="heart" size={28} />
          <p>You're not following any hospitals yet.</p>
          <Link to="/hospitals" className="btn btn-outline btn-sm">
            Explore hospitals
          </Link>
        </div>
      ) : (
        <div className="card-grid">
          {data.hospitals.map((h) => (
            <HospitalCard key={h.id} hospital={h} />
          ))}
        </div>
      )}
    </div>
  );
}
