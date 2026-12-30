import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api, { errorMessage } from "../api.js";
import Icon from "../components/Icon.jsx";
import { formatINR } from "../utils.js";

// Loads Razorpay's checkout script once (https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/)
function loadRazorpay() {
  return new Promise((resolve, reject) => {
    if (window.Razorpay) return resolve(window.Razorpay);
    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.onload = () => resolve(window.Razorpay);
    script.onerror = () => reject(new Error("Could not load Razorpay. Check your internet connection."));
    document.body.appendChild(script);
  });
}

const METHODS = [
  { value: "upi", label: "UPI", hint: "Pay with any UPI app", icon: "qr" },
  { value: "card", label: "Debit / Credit card", hint: "Visa, Mastercard, RuPay", icon: "card" },
  { value: "netbanking", label: "Net banking", hint: "All major banks", icon: "bank" },
  { value: "cod", label: "Cash on delivery", hint: "Pay when your medicines arrive", icon: "cash", orderOnly: true },
];

export default function Payment() {
  const { id } = useParams();
  const [payment, setPayment] = useState(null);
  const [method, setMethod] = useState("upi");

  useEffect(() => {
    if (payment?.gateway === "razorpay" && method !== "cod" && method !== "online") setMethod("online");
  }, [payment, method]);
  const [error, setError] = useState("");
  const [processing, setProcessing] = useState(false);

  useEffect(() => {
    api.get(`/payments/${id}/`).then((r) => setPayment(r.data)).catch((err) => setError(errorMessage(err)));
  }, [id]);

  // Real Razorpay Checkout: the card/UPI details are entered on Razorpay's secure window,
  // then our server verifies the signature before confirming the booking/order.
  const payWithRazorpay = async () => {
    setProcessing(true);
    setError("");
    try {
      const Razorpay = await loadRazorpay();
      const rzp = new Razorpay({
        ...payment.checkout,
        theme: { color: "#0b7a75" },
        modal: {
          ondismiss: () => {
            setProcessing(false);
            setError("Payment window closed before finishing. You can try again.");
          },
        },
        handler: async (response) => {
          try {
            const { data } = await api.post(`/payments/${id}/verify/`, response);
            setPayment(data);
          } catch (err) {
            setError(errorMessage(err));
          } finally {
            setProcessing(false);
          }
        },
      });
      rzp.on("payment.failed", (response) => {
        const reason = response?.error?.description || "Payment failed.";
        api.post(`/payments/${id}/failed/`, { reason, razorpay_payment_id: response?.error?.metadata?.payment_id || "" }).catch(() => {});
        setError(`${reason} You can try again with another method.`);
      });
      rzp.open();
    } catch (err) {
      setProcessing(false);
      setError(err.message || errorMessage(err));
    }
  };

  const pay = async (outcome) => {
    if (payment.gateway === "razorpay" && method !== "cod") {
      payWithRazorpay();
      return;
    }
    setProcessing(true);
    setError("");
    try {
      await new Promise((resolve) => setTimeout(resolve, 900)); // feels like a real gateway
      const { data } = await api.post(`/payments/${id}/confirm/`, { method, outcome });
      setPayment(data);
      if (data.status === "failed") setError(data.failure_reason || "Payment failed. Please try again.");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setProcessing(false);
    }
  };

  if (!payment) {
    return (
      <div className="container page narrow">
        {error ? <div className="alert alert-error">{error}</div> : <div className="card sk-pay"><div className="sk sk-line w-50" /><div className="sk sk-block" /></div>}
      </div>
    );
  }

  const isAppointment = payment.purpose === "appointment";
  const myListLink = isAppointment ? "/appointments" : "/orders";
  const myListLabel = isAppointment ? "View my appointments" : "Track my order";

  if (payment.status === "success" || payment.status === "cod_pending") {
    return (
      <div className="container page narrow">
        <div className="card result-card">
          <div className="success-ring">
            <Icon name="check" size={36} stroke={2.6} />
          </div>
          <h2>{payment.status === "success" ? "Payment successful" : "Order placed"}</h2>
          <p className="muted">{payment.description}</p>
          <div className="receipt">
            <div>
              <span>Amount</span>
              <strong>{formatINR(payment.amount)}</strong>
            </div>
            <div>
              <span>Method</span>
              <strong>{payment.status === "cod_pending" ? "Cash on delivery" : (payment.method || "online").toUpperCase()}</strong>
            </div>
            <div>
              <span>Transaction ID</span>
              <code>{payment.transaction_id}</code>
            </div>
            {payment.razorpay_payment_id && (
              <div>
                <span>Razorpay payment ID</span>
                <code>{payment.razorpay_payment_id}</code>
              </div>
            )}
          </div>
          <div className="result-actions">
            <Link to={myListLink} className="btn btn-primary">
              {myListLabel}
            </Link>
            <Link to="/" className="btn btn-ghost">
              Back to home
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (payment.status === "refunded") {
    return (
      <div className="container page narrow">
        <div className="card result-card">
          <h2>Refunded</h2>
          <p className="muted">This payment was refunded because the booking or order was cancelled.</p>
          <Link to={myListLink} className="btn btn-primary">
            {myListLabel}
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="container page narrow">
      <div className="card pay-card">
        {payment.gateway === "razorpay" ? (
          <div className="secure-banner">
            <Icon name="shield" size={16} /> Secured by Razorpay · UPI, cards, net banking & wallets
          </div>
        ) : (
          <div className="test-banner">
            <Icon name="info" size={16} /> Demo mode: simulated payment, no real money is charged
          </div>
        )}

        <div className="pay-summary">
          <div>
            <div className="small muted">{isAppointment ? "Doctor consultation" : "Medicine order"}</div>
            <div className="pay-desc">{payment.description}</div>
          </div>
          <div className="amount">{formatINR(payment.amount)}</div>
        </div>

        <h4 className="card-title">Payment method</h4>
        <div className="method-list">
          {(payment.gateway === "razorpay"
            ? [{ value: "online", label: "Pay online", hint: "UPI, debit/credit card, net banking, wallets", icon: "shield" }, ...METHODS.filter((m) => m.value === "cod")]
            : METHODS
          ).filter((m) => !m.orderOnly || payment.purpose === "order").map((m) => (
            <label key={m.value} className={`method ${method === m.value ? "selected" : ""}`}>
              <input type="radio" name="method" value={m.value} checked={method === m.value} onChange={() => setMethod(m.value)} />
              <span className="method-icon">
                <Icon name={m.icon} size={20} />
              </span>
              <div className="method-text">
                <strong>{m.label}</strong>
                <div className="small muted">{m.hint}</div>
              </div>
              <span className="radio-dot" />
            </label>
          ))}
        </div>

        {error && <div className="alert alert-error">{error}</div>}

        <button className="btn btn-primary btn-block btn-lg" disabled={processing} onClick={() => pay("success")}>
          {processing ? "Processing…" : method === "cod" ? "Place order, pay on delivery" : `Pay ${formatINR(payment.amount)}`}
        </button>
        {method !== "cod" && payment.gateway !== "razorpay" && (
          <button className="link-btn btn-block small" disabled={processing} onClick={() => pay("failure")}>
            Simulate a failed payment (for testing)
          </button>
        )}
        <p className="secure-note small muted">
          <Icon name="shield" size={16} /> Transaction ID {payment.transaction_id}
        </p>
      </div>
    </div>
  );
}
