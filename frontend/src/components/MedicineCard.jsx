import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { errorMessage } from "../api.js";
import { useAuth } from "../context/AuthContext.jsx";
import { useCart } from "../context/CartContext.jsx";
import { formatINR } from "../utils.js";
import Icon from "./Icon.jsx";
import { useToast } from "./Toast.jsx";

export default function MedicineCard({ medicine }) {
  const { user } = useAuth();
  const { addToCart } = useCart();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [state, setState] = useState("idle"); // idle | adding | added

  const outOfStock = medicine.stock <= 0;
  const lowStock = !outOfStock && medicine.stock <= 10;

  const handleAdd = async () => {
    if (!user) {
      navigate("/login", { state: { from: location.pathname } });
      return;
    }
    setState("adding");
    try {
      await addToCart(medicine.id, 1);
      setState("added");
      toast(`${medicine.name} added to cart`);
      setTimeout(() => setState("idle"), 1500);
    } catch (err) {
      setState("idle");
      toast(errorMessage(err), "error");
    }
  };

  return (
    <article className="card medicine-card">
      <Link to={`/medicines/${medicine.id}`} className="medicine-thumb" aria-label={medicine.name}>
        <span>{medicine.category_icon}</span>
        {medicine.discount_percent > 0 && <span className="off-badge">{medicine.discount_percent}% off</span>}
      </Link>
      <Link to={`/medicines/${medicine.id}`} className="medicine-name">{medicine.name}</Link>
      <div className="small muted">{medicine.pack_size}</div>
      <div className="small muted">{medicine.manufacturer}</div>
      <div className="tag-row">
        {medicine.requires_prescription && (
          <span className="tag tag-amber">
            <Icon name="file" size={13} /> Rx required
          </span>
        )}
        {lowStock && <span className="tag tag-red">Only {medicine.stock} left</span>}
      </div>

      <div className="price-row">
        <span className="price">{formatINR(medicine.price)}</span>
        {medicine.discount_percent > 0 && <span className="mrp">{formatINR(medicine.mrp)}</span>}
      </div>
      {medicine.unit_price && <div className="unit-price">{formatINR(medicine.unit_price)} / {medicine.unit_label}</div>}
      {medicine.alternative_count > 0 && (
        <Link to={`/medicines/${medicine.id}#alternatives`} className="alt-hint">
          {medicine.alternative_count} alternative{medicine.alternative_count > 1 ? "s" : ""} with same composition
        </Link>
      )}

      <button
        className={`btn btn-block ${state === "added" ? "btn-success" : "btn-soft"}`}
        onClick={handleAdd}
        disabled={outOfStock || state === "adding"}
      >
        {outOfStock ? (
          "Out of stock"
        ) : state === "adding" ? (
          "Adding…"
        ) : state === "added" ? (
          <>
            <Icon name="check" size={18} /> Added
          </>
        ) : (
          <>
            <Icon name="plus" size={18} /> Add to cart
          </>
        )}
      </button>
    </article>
  );
}
