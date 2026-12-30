import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api, { errorMessage } from "../api.js";
import Icon from "../components/Icon.jsx";
import Skeleton from "../components/Skeleton.jsx";
import { useToast } from "../components/Toast.jsx";
import { useAuth } from "../context/AuthContext.jsx";
import { useCart } from "../context/CartContext.jsx";
import { formatINR } from "../utils.js";

export default function Cart() {
  const { user } = useAuth();
  const { refreshCart } = useCart();
  const toast = useToast();
  const navigate = useNavigate();

  const [items, setItems] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [address, setAddress] = useState(user?.address || "");
  const [phone, setPhone] = useState(user?.phone || "");
  const [error, setError] = useState("");
  const [placing, setPlacing] = useState(false);

  const load = useCallback(async () => {
    try {
      const [itemsRes, summaryRes] = await Promise.all([api.get("/cart/"), api.get("/cart/summary/")]);
      setItems(itemsRes.data);
      setSummary(summaryRes.data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const changeQuantity = async (item, quantity) => {
    setError("");
    try {
      if (quantity < 1) {
        await api.delete(`/cart/${item.id}/`);
        toast(`${item.medicine.name} removed`);
      } else {
        await api.patch(`/cart/${item.id}/`, { quantity });
      }
      await load();
      refreshCart();
    } catch (err) {
      toast(errorMessage(err), "error");
    }
  };

  const placeOrder = async () => {
    if (!address.trim()) {
      setError("Please enter a delivery address.");
      return;
    }
    setPlacing(true);
    setError("");
    try {
      const { data: order } = await api.post("/orders/checkout/", { address, phone });
      const { data: payment } = await api.post("/payments/", { purpose: "order", object_id: order.id });
      refreshCart();
      navigate(`/pay/${payment.id}`);
    } catch (err) {
      setError(errorMessage(err));
      load();
    } finally {
      setPlacing(false);
    }
  };

  if (loading) return <div className="container page"><Skeleton count={3} /></div>;

  if (items.length === 0) {
    return (
      <div className="container page narrow">
        <div className="card empty-state">
          <span className="empty-badge">
            <Icon name="cart" size={30} />
          </span>
          <h2>Your cart is empty</h2>
          <p className="muted">Add medicines and health products to get started.</p>
          <Link to="/medicines" className="btn btn-primary">
            Browse pharmacy
          </Link>
        </div>
      </div>
    );
  }

  const subtotal = Number(summary?.subtotal || 0);
  const freeAbove = Number(summary?.free_delivery_above || 499);
  const progress = Math.min(100, Math.round((subtotal / freeAbove) * 100));

  return (
    <div className="container page">
      <div className="page-head">
        <h1>Your cart</h1>
        <Link to="/medicines" className="btn btn-ghost btn-sm">
          <Icon name="plus" size={16} /> Add more items
        </Link>
      </div>

      <div className="detail-layout">
        <section className="card">
          <div className="delivery-progress">
            {subtotal >= freeAbove ? (
              <span>
                <Icon name="truck" size={18} /> You've unlocked <strong>free delivery</strong>
              </span>
            ) : (
              <span>
                <Icon name="truck" size={18} /> Add <strong>{formatINR(freeAbove - subtotal)}</strong> more for free delivery
              </span>
            )}
            <div className="bar">
              <div style={{ width: `${progress}%` }} />
            </div>
          </div>

          {items.map((item) => (
            <div key={item.id} className="cart-row">
              <div className="medicine-thumb small-thumb">
                <span>{item.medicine.category_icon}</span>
              </div>
              <div className="cart-info">
                <strong>{item.medicine.name}</strong>
                <div className="small muted">{item.medicine.pack_size}</div>
                {item.medicine.requires_prescription && (
                  <span className="tag tag-amber">
                    <Icon name="file" size={13} /> Rx required
                  </span>
                )}
                <div className="small muted">{formatINR(item.medicine.price)} each</div>
              </div>
              <div className="qty">
                <button onClick={() => changeQuantity(item, item.quantity - 1)} aria-label={item.quantity === 1 ? "Remove" : "Decrease"}>
                  <Icon name={item.quantity === 1 ? "x" : "minus"} size={16} stroke={2.2} />
                </button>
                <span>{item.quantity}</span>
                <button onClick={() => changeQuantity(item, item.quantity + 1)} aria-label="Increase">
                  <Icon name="plus" size={16} stroke={2.2} />
                </button>
              </div>
              <div className="cart-total">
                <strong>{formatINR(item.line_total)}</strong>
                <button className="link-btn small" onClick={() => changeQuantity(item, 0)}>
                  Remove
                </button>
              </div>
            </div>
          ))}
        </section>

        <aside className="card booking-card">
          <h3 className="card-title">Order summary</h3>
          <div className="fee-line">
            <span className="muted">Items ({summary.count})</span>
            <span>{formatINR(summary.subtotal)}</span>
          </div>
          <div className="fee-line">
            <span className="muted">Delivery</span>
            <span className={Number(summary.delivery_fee) === 0 ? "text-green" : ""}>
              {Number(summary.delivery_fee) === 0 ? "FREE" : formatINR(summary.delivery_fee)}
            </span>
          </div>
          <div className="fee-line total-line">
            <span>To pay</span>
            <strong>{formatINR(summary.total)}</strong>
          </div>

          <div className="form">
            <label htmlFor="address">Delivery address</label>
            <textarea id="address" rows={3} value={address} onChange={(e) => setAddress(e.target.value)} placeholder="House no, street, area, city, PIN" />
            <label htmlFor="phone">Mobile number</label>
            <input id="phone" value={phone} onChange={(e) => setPhone(e.target.value)} inputMode="numeric" placeholder="For delivery updates" />
          </div>

          {summary.needs_prescription && (
            <div className="note note-amber">
              <Icon name="file" size={18} /> Some items need a valid prescription. The pharmacist will check it at delivery.
            </div>
          )}
          {error && <div className="alert alert-error">{error}</div>}
          <button className="btn btn-primary btn-block btn-lg" onClick={placeOrder} disabled={placing}>
            {placing ? "Placing order…" : `Place order · ${formatINR(summary.total)}`}
          </button>
        </aside>
      </div>
    </div>
  );
}
