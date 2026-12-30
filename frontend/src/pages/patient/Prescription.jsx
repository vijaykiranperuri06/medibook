import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import api, { errorMessage } from "../../api.js";
import Icon from "../../components/Icon.jsx";
import Skeleton from "../../components/Skeleton.jsx";
import { useToast } from "../../components/Toast.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import { useCart } from "../../context/CartContext.jsx";
import { formatDate, formatTime } from "../../utils.js";

// Printable e-prescription (like the downloadable prescription on large health apps).
// "Download PDF" uses the browser's print dialog -> "Save as PDF".
export default function Prescription() {
  const { id } = useParams();
  const { user } = useAuth();
  const { refreshCart } = useCart();
  const toast = useToast();
  const [appt, setAppt] = useState(null);
  const [error, setError] = useState("");
  const [adding, setAdding] = useState(false);

  useEffect(() => {
    api.get(`/appointments/${id}/`).then((r) => setAppt(r.data)).catch((err) => setError(errorMessage(err)));
  }, [id]);

  useEffect(() => {
    if (appt) document.title = `Prescription - ${appt.doctor_name} - ${appt.date}`;
    return () => {
      document.title = "MediBook";
    };
  }, [appt]);

  const orderMedicines = async () => {
    setAdding(true);
    try {
      const { data } = await api.post("/assistant/chat/", { message: "", attachment_text: appt.prescription, lang: "en" });
      const items = (data.prescription?.matches || []).filter((m) => m.in_stock).map((m) => ({ medicine_id: m.medicine_id, quantity: m.quantity }));
      if (!items.length) {
        toast("None of these medicines are in our store.", "error");
        return;
      }
      const res = await api.post("/cart/bulk/", { items });
      refreshCart();
      toast(`${res.data.added.length} medicine${res.data.added.length !== 1 ? "s" : ""} added to your cart`);
    } catch (err) {
      toast(errorMessage(err), "error");
    } finally {
      setAdding(false);
    }
  };

  if (error) return <div className="container page"><div className="alert alert-error">{error}</div></div>;
  if (!appt) return <div className="container page"><Skeleton count={2} /></div>;
  if (appt.status !== "completed") {
    return (
      <div className="container page">
        <div className="empty">
          <Icon name="file" size={28} />
          <p>The prescription will be ready after your consultation.</p>
          <Link to="/appointments" className="btn btn-outline btn-sm">Back to appointments</Link>
        </div>
      </div>
    );
  }

  const lines = (appt.prescription || "").split("\n").map((l) => l.trim()).filter(Boolean);

  return (
    <div className="container page rx-page">
      <div className="rx-actions no-print">
        <Link to="/appointments" className="btn btn-ghost btn-sm"><Icon name="arrowLeft" size={16} /> Appointments</Link>
        <div className="rx-actions-right">
          {lines.length > 0 && (
            <button className="btn btn-outline btn-sm" onClick={orderMedicines} disabled={adding}>
              <Icon name="cart" size={16} /> {adding ? "Adding…" : "Order these medicines"}
            </button>
          )}
          <button className="btn btn-primary btn-sm" onClick={() => window.print()}>
            <Icon name="printer" size={16} /> Print / Save as PDF
          </button>
        </div>
      </div>

      <article className="rx-sheet">
        <header className="rx-head">
          <div>
            <h2>{appt.doctor_name}</h2>
            <p>{appt.specialty_name}</p>
            <p className="small">{appt.hospital_name}</p>
            <p className="small muted">{appt.hospital_address}{appt.hospital_city ? `, ${appt.hospital_city}` : ""}</p>
          </div>
          <div className="rx-brand">
            <span className="brand-mark">+</span>
            <strong>MediBook</strong>
            <span className="small muted">e-Prescription</span>
          </div>
        </header>

        <section className="rx-patient">
          <div><span>Patient</span><strong>{[user?.first_name, user?.last_name].filter(Boolean).join(" ") || user?.username}</strong></div>
          {user?.age != null && <div><span>Age</span><strong>{user.age} yrs</strong></div>}
          <div><span>Visit</span><strong>{formatDate(appt.date)}, {formatTime(appt.time)}</strong></div>
          <div><span>Ref. no.</span><strong>MB-{String(appt.id).padStart(6, "0")}</strong></div>
        </section>

        {appt.reason && (
          <section className="rx-block">
            <h4>Chief complaint</h4>
            <p>{appt.reason}</p>
          </section>
        )}
        <section className="rx-block">
          <h4>Diagnosis</h4>
          <p><strong>{appt.diagnosis || "—"}</strong></p>
        </section>

        <section className="rx-block">
          <h4 className="rx-symbol">℞</h4>
          {lines.length ? (
            <ol className="rx-lines">
              {lines.map((l, i) => <li key={i}>{l}</li>)}
            </ol>
          ) : (
            <p className="muted">No medicines prescribed.</p>
          )}
        </section>

        {appt.doctor_notes && (
          <section className="rx-block">
            <h4>Advice</h4>
            <p>{appt.doctor_notes}</p>
          </section>
        )}

        <footer className="rx-foot">
          <div className="small muted">
            Issued on {formatDate(appt.date)} via MediBook.
            <br />
            This is a digitally generated prescription for the consultation above. Follow your doctor's instructions; don't share or reuse it for anyone else.
          </div>
          <div className="rx-sign">
            <span className="sign-line" />
            <strong>{appt.doctor_name}</strong>
            <span className="small muted">{appt.specialty_name}</span>
          </div>
        </footer>
      </article>
    </div>
  );
}
