import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api, { errorMessage } from "../api.js";
import ConfirmButton from "../components/ConfirmButton.jsx";
import Icon from "../components/Icon.jsx";
import Skeleton from "../components/Skeleton.jsx";
import { useToast } from "../components/Toast.jsx";
import { STATUS_LABELS, formatDate, formatINR } from "../utils.js";

const STEPS = ["placed", "shipped", "delivered"];

function Tracker({ status }) {
  if (status === "cancelled" || status === "pending_payment") return null;
  const current = STEPS.indexOf(status);
  return (
    <ol className="tracker">
      {["Placed", "Shipped", "Delivered"].map((label, i) => (
        <li key={label} className={i <= current ? "done" : ""}>
          <span className="t-dot">{i <= current && <Icon name="check" size={12} stroke={3} />}</span>
          {label}
        </li>
      ))}
    </ol>
  );
}

export default function MyOrders() {
  const navigate = useNavigate();
  const toast = useToast();
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    api
      .get("/orders/")
      .then((r) => setOrders(r.data))
      .catch((err) => setError(errorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const cancel = async (order) => {
    try {
      await api.post(`/orders/${order.id}/cancel/`);
      toast(`Order #${order.id} cancelled`);
      load();
    } catch (err) {
      toast(errorMessage(err), "error");
    }
  };

  const payNow = async (order) => {
    try {
      const { data } = await api.post("/payments/", { purpose: "order", object_id: order.id });
      navigate(`/pay/${data.id}`);
    } catch (err) {
      toast(errorMessage(err), "error");
    }
  };

  return (
    <div className="container page">
      <div className="page-head">
        <h1>My orders</h1>
        <Link to="/medicines" className="btn btn-primary btn-sm">
          <Icon name="pill" size={16} /> Shop pharmacy
        </Link>
      </div>

      {loading ? (
        <Skeleton count={2} />
      ) : error ? (
        <div className="alert alert-error">{error}</div>
      ) : orders.length === 0 ? (
        <div className="empty">
          <Icon name="bag" size={28} />
          <p>You haven't ordered anything yet.</p>
          <Link to="/medicines" className="btn btn-outline btn-sm">
            Browse pharmacy
          </Link>
        </div>
      ) : (
        <div className="list">
          {orders.map((o) => (
            <article key={o.id} className={`card order-card ${o.status === "cancelled" ? "dimmed" : ""}`}>
              <div className="order-head">
                <div>
                  <strong>Order #{o.id}</strong>
                  <div className="small muted">
                    {formatDate(o.created_at)} · {o.items.length} item{o.items.length !== 1 ? "s" : ""}
                  </div>
                </div>
                <span className={`status status-${o.status}`}>{STATUS_LABELS[o.status] || o.status}</span>
              </div>

              <Tracker status={o.status} />

              <ul className="order-items">
                {o.items.map((it) => (
                  <li key={it.id}>
                    <span>
                      {it.medicine_name} <span className="muted">× {it.quantity}</span>
                    </span>
                    <span>{formatINR(it.line_total)}</span>
                  </li>
                ))}
                <li className="muted">
                  <span>Delivery</span>
                  <span>{Number(o.delivery_fee) === 0 ? "FREE" : formatINR(o.delivery_fee)}</span>
                </li>
                <li className="order-total">
                  <span>Total</span>
                  <span>{formatINR(o.total)}</span>
                </li>
              </ul>

              <div className="order-foot">
                <div className="info-line muted small">
                  <Icon name="pin" size={16} /> {o.address}
                </div>
                <div className="card-actions">
                  {o.status === "pending_payment" && (
                    <button className="btn btn-primary btn-sm" onClick={() => payNow(o)}>
                      Pay now
                    </button>
                  )}
                  {["pending_payment", "placed"].includes(o.status) && (
                    <ConfirmButton label="Cancel order" confirmLabel="Tap to confirm" onConfirm={() => cancel(o)} />
                  )}
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
