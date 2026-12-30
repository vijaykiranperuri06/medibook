import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api, { errorMessage } from "../api.js";
import Icon from "../components/Icon.jsx";
import MedicineCard from "../components/MedicineCard.jsx";
import Skeleton from "../components/Skeleton.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { useCart } from "../context/CartContext.jsx";
import { formatINR } from "../utils.js";

export default function Medicines() {
  const { user } = useAuth();
  const { summary } = useCart();
  const [params, setParams] = useSearchParams();
  const [medicines, setMedicines] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState(params.get("search") || "");

  const queryString = params.toString();
  const activeCategory = params.get("category") || "";

  useEffect(() => {
    api.get("/medicine-categories/").then((r) => setCategories(r.data)).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    setError("");
    api
      .get(`/medicines/?${queryString}`)
      .then((r) => setMedicines(r.data))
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
          <h1>Pharmacy</h1>
          <p className="muted">Genuine medicines and health essentials, delivered.</p>
        </div>
      </div>

      <div className="promo-strip">
        <span className="promo-item">
          <Icon name="truck" size={20} />
          <span>
            <strong>Free delivery</strong> on orders above ₹499
          </span>
        </span>
        <span className="promo-sep" />
        <span className="promo-item">
          <Icon name="file" size={20} />
          <span>Keep your prescription ready for Rx medicines</span>
        </span>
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
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search medicines, salts or brands" />
        </label>
        <button className="btn btn-primary">Search</button>
      </form>

      <div className="chips scroll-chips">
        <button className={`chip chip-btn ${activeCategory === "" ? "active" : ""}`} onClick={() => updateParam("category", "")}>
          All
        </button>
        {categories.map((c) => (
          <button
            key={c.id}
            className={`chip chip-btn ${activeCategory === String(c.id) ? "active" : ""}`}
            onClick={() => updateParam("category", String(c.id))}
          >
            {c.icon} {c.name}
          </button>
        ))}
      </div>

      {loading ? (
        <Skeleton variant="grid" count={8} />
      ) : error ? (
        <div className="alert alert-error">{error}</div>
      ) : medicines.length === 0 ? (
        <div className="empty">
          <Icon name="pill" size={28} />
          <p>No medicines found.</p>
        </div>
      ) : (
        <div className="medicine-grid">
          {medicines.map((m) => (
            <MedicineCard key={m.id} medicine={m} />
          ))}
        </div>
      )}

      {user && summary.count > 0 && (
        <Link to="/cart" className="cart-float">
          <span className="cf-left">
            <Icon name="cart" size={20} />
            {summary.count} item{summary.count !== 1 ? "s" : ""} · {formatINR(summary.total)}
          </span>
          <span className="cf-right">
            View cart <Icon name="chevronRight" size={18} />
          </span>
        </Link>
      )}
    </div>
  );
}
