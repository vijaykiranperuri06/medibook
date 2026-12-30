import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import api, { errorMessage } from "../api.js";
import Icon from "../components/Icon.jsx";
import Skeleton from "../components/Skeleton.jsx";
import { useToast } from "../components/Toast.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { useCart } from "../context/CartContext.jsx";
import { deliveryEstimate, formatINR } from "../utils.js";

function diffLabel(p) {
  if (p < 0) return { text: `${Math.abs(p)}% cheaper`, tone: "green" };
  if (p > 0) return { text: `${p}% costlier`, tone: "muted" };
  return { text: "Same price", tone: "muted" };
}

export default function MedicineDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const { addToCart, summary } = useCart();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [med, setMed] = useState(null);
  const [alts, setAlts] = useState([]);
  const [qty, setQty] = useState(1);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(null);
  const altRef = useRef(null);

  useEffect(() => {
    setMed(null);
    setQty(1);
    setError("");
    api.get(`/medicines/${id}/`).then((r) => setMed(r.data)).catch((err) => setError(errorMessage(err)));
    api.get(`/medicines/${id}/alternatives/`).then((r) => setAlts(r.data)).catch(() => setAlts([]));
  }, [id]);

  useEffect(() => {
    if (med && location.hash === "#alternatives" && altRef.current) setTimeout(() => altRef.current?.scrollIntoView({ behavior: "smooth" }), 100);
  }, [med, alts, location.hash]);

  const add = async (medicine, quantity) => {
    if (!user) {
      navigate("/login", { state: { from: location.pathname } });
      return;
    }
    if (user.role !== "patient") {
      toast("Only patient accounts can order medicines.", "error");
      return;
    }
    setBusy(medicine.id);
    try {
      await addToCart(medicine.id, quantity);
      toast(`${medicine.name} added to cart`);
    } catch (err) {
      toast(errorMessage(err), "error");
    } finally {
      setBusy(null);
    }
  };

  if (error) return <div className="container page"><div className="alert alert-error">{error}</div></div>;
  if (!med) return <div className="container page"><Skeleton count={2} /></div>;

  const out = med.stock <= 0;
  const cheapest = alts.find((a) => a.price_diff_percent < 0 && a.stock > 0);
  const freeAbove = Number(summary?.free_delivery_above || 499);

  return (
    <div className="container page">
      <nav className="crumbs small">
        <Link to="/medicines">Pharmacy</Link> <Icon name="chevronRight" size={14} />
        <Link to={`/medicines?category=${med.category}`}>{med.category_name}</Link> <Icon name="chevronRight" size={14} />
        <span>{med.name}</span>
      </nav>

      <div className="med-layout">
        <section className="card med-main">
          <div className="med-hero">
            <div className="med-hero-icon">
              <span>{med.category_icon}</span>
              {med.discount_percent > 0 && <span className="off-badge">{med.discount_percent}% off</span>}
            </div>
            <div className="med-hero-text">
              <h1>{med.name}</h1>
              <p className="muted">{med.manufacturer}</p>
              <div className="tag-row">
                <span className="tag"><Icon name="pill" size={13} /> {med.composition}</span>
                {med.requires_prescription ? (
                  <span className="tag tag-amber"><Icon name="file" size={13} /> Prescription required</span>
                ) : (
                  <span className="tag tag-green"><Icon name="check" size={13} /> No prescription needed</span>
                )}
              </div>
            </div>
          </div>

          {med.description && (
            <div className="med-section">
              <h3>About this medicine</h3>
              <p>{med.description}</p>
            </div>
          )}

          <div className="med-section">
            <h3>Product details</h3>
            <dl className="spec-list">
              <dt>Composition</dt><dd>{med.composition || "—"}</dd>
              <dt>Pack size</dt><dd>{med.pack_size}</dd>
              <dt>Manufacturer</dt><dd>{med.manufacturer}</dd>
              <dt>Category</dt><dd>{med.category_name}</dd>
            </dl>
          </div>

          <div className="med-note small">
            <Icon name="info" size={16} />
            <span>Use only as directed on the pack or by your doctor or pharmacist. Medicines with the same composition contain the same active ingredient but may differ in brand, price and inactive ingredients. Ask your doctor before switching a prescribed brand.</span>
          </div>

          <div className="med-section" id="alternatives" ref={altRef}>
            <h3>Alternatives with the same composition</h3>
            {alts.length === 0 ? (
              <p className="muted small">No other brands with this exact composition in our store yet.</p>
            ) : (
              <div className="alt-list">
                {alts.map((a) => {
                  const d = diffLabel(a.price_diff_percent);
                  return (
                    <div key={a.id} className="alt-row">
                      <Link to={`/medicines/${a.id}`} className="alt-name">
                        <strong>{a.name}</strong>
                        <span className="small muted">{a.manufacturer} · {a.pack_size}</span>
                      </Link>
                      <div className="alt-price">
                        <strong>{formatINR(a.price)}</strong>
                        {a.unit_price && <span className="small muted">{formatINR(a.unit_price)} / {a.unit_label}</span>}
                      </div>
                      <span className={`diff diff-${d.tone}`}>{d.text}</span>
                      <button className="btn btn-soft btn-sm" onClick={() => add(a, 1)} disabled={a.stock <= 0 || busy === a.id}>
                        {a.stock <= 0 ? "Out of stock" : busy === a.id ? "…" : <><Icon name="plus" size={15} /> Add</>}
                      </button>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </section>

        <aside className="card med-buy">
          <div className="price-row big">
            <span className="price">{formatINR(med.price)}</span>
            {med.discount_percent > 0 && (
              <>
                <span className="mrp">MRP {formatINR(med.mrp)}</span>
                <span className="save-tag">{med.discount_percent}% off</span>
              </>
            )}
          </div>
          {med.unit_price && <div className="unit-price">{formatINR(med.unit_price)} per {med.unit_label} · inclusive of all taxes</div>}

          {cheapest && (
            <Link to={`/medicines/${cheapest.id}`} className="cheaper-box">
              <Icon name="rupee" size={16} />
              <span>Save {Math.abs(cheapest.price_diff_percent)}% per {med.unit_label || "pack"} with <strong>{cheapest.name}</strong> (same composition)</span>
            </Link>
          )}

          {!out && (
            <div className="qty-picker">
              <span className="small muted">Quantity</span>
              <div className="sr-qty big">
                <button type="button" onClick={() => setQty((q) => Math.max(1, q - 1))} aria-label="Decrease">−</button>
                <span>{qty}</span>
                <button type="button" onClick={() => setQty((q) => Math.min(10, Math.min(med.stock, q + 1)))} aria-label="Increase">+</button>
              </div>
            </div>
          )}
          <button className="btn btn-primary btn-block btn-lg" onClick={() => add(med, qty)} disabled={out || busy === med.id}>
            {out ? "Out of stock" : busy === med.id ? "Adding…" : <><Icon name="cart" size={18} /> Add to cart · {formatINR(Number(med.price) * qty)}</>}
          </button>
          {!out && med.stock <= 10 && <p className="small text-red center">Only {med.stock} left in stock</p>}

          <ul className="trust-list small">
            <li><Icon name="truck" size={16} /> Delivery by <strong>{deliveryEstimate()}</strong></li>
            <li><Icon name="package" size={16} /> Free delivery on orders above {formatINR(freeAbove)}</li>
            <li><Icon name="shield" size={16} /> Genuine medicines from licensed pharmacists</li>
            {med.requires_prescription && <li><Icon name="file" size={16} /> Keep your prescription ready; it's checked at delivery</li>}
          </ul>
        </aside>
      </div>
    </div>
  );
}
