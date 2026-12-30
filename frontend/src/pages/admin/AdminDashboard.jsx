import { useEffect, useState } from "react";
import api, { API_URL, errorMessage } from "../../api.js";
import { BarList, DashHeader, Panel, StatCard, StatGrid } from "../../components/DashKit.jsx";
import Icon from "../../components/Icon.jsx";
import Skeleton from "../../components/Skeleton.jsx";
import { ROLE_LABELS, STATUS_LABELS, formatDateTime, formatINR } from "../../utils.js";

const METHOD_LABEL = { upi: "UPI", card: "Card", netbanking: "Net banking", wallet: "Wallet", cod: "Cash on delivery", emi: "EMI", paylater: "Pay later", "": "Other" };

function ActivityChart({ days }) {
  const max = Math.max(1, ...days.map((d) => d.bookings + d.orders));
  return (
    <div className="col-chart">
      {days.map((d) => (
        <div key={d.date} className="col">
          <div className="col-stack" title={`${d.bookings} bookings, ${d.orders} orders`}>
            <span className="seg-a" style={{ height: `${(d.bookings / max) * 100}%` }} />
            <span className="seg-b" style={{ height: `${(d.orders / max) * 100}%` }} />
          </div>
          <span className="col-label">{new Date(`${d.date}T00:00:00`).toLocaleDateString("en-IN", { weekday: "short" })}</span>
        </div>
      ))}
    </div>
  );
}

export default function AdminDashboard() {
  const [data, setData] = useState(null);
  const [users, setUsers] = useState(null);
  const [role, setRole] = useState("");
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/platform/dashboard/").then((r) => setData(r.data)).catch((err) => setError(errorMessage(err)));
  }, []);

  useEffect(() => {
    const t = setTimeout(() => {
      api.get("/platform/users/", { params: { role: role || undefined, search: search || undefined } }).then((r) => setUsers(r.data)).catch(() => {});
    }, 250);
    return () => clearTimeout(t);
  }, [role, search]);

  if (error) return <div className="container page"><div className="alert alert-error">{error}</div></div>;
  if (!data) return <div className="container page"><Skeleton count={3} /></div>;
  const s = data.stats;
  const djangoAdmin = API_URL.startsWith("http") ? API_URL.replace(/\/api\/?$/, "/admin/") : null;

  return (
    <div className="container page">
      <DashHeader eyebrow="Platform admin" title="Platform overview" subtitle="Everything happening across MediBook.">
        <span className={`pill big-pill ${data.gateway === "razorpay" ? "" : "pill-amber"}`}>
          <Icon name="wallet" size={15} /> {data.gateway === "razorpay" ? "Razorpay connected" : "Simulated payments"}
        </span>
        {djangoAdmin && (
          <a href={djangoAdmin} target="_blank" rel="noreferrer" className="btn btn-outline">
            <Icon name="settings" size={17} /> Django admin
          </a>
        )}
      </DashHeader>

      <StatGrid>
        <StatCard icon="users" label="Patients" value={s.patients} />
        <StatCard icon="stethoscope" label="Doctors" value={s.doctors} tone="blue" />
        <StatCard icon="building" label="Hospitals" value={s.hospitals} tone="blue" />
        <StatCard icon="calendar" label="Appointments" value={s.appointments} tone="green" />
        <StatCard icon="package" label="Medicine orders" value={s.orders} tone="green" />
        <StatCard icon="rupee" label="Revenue collected" value={formatINR(s.revenue)} hint={`${formatINR(s.refunds)} refunded`} tone="amber" />
      </StatGrid>

      <div className="dash-grid three">
        <Panel title="Last 7 days">
          <ActivityChart days={data.activity_7d} />
          <div className="legend"><span className="lg-a" /> Bookings <span className="lg-b" /> Orders</div>
        </Panel>
        <Panel title="Revenue by source">
          <BarList
            items={[
              { label: "Consultations", value: Number(s.revenue_appointments), display: formatINR(s.revenue_appointments) },
              { label: "Medicines", value: Number(s.revenue_orders), display: formatINR(s.revenue_orders) },
            ]}
          />
          <div className="small muted label-sm mt-16">Payment methods</div>
          <BarList items={data.payments_by_method.map((m) => ({ label: METHOD_LABEL[m.method] || m.method, value: Number(m.amount), display: formatINR(m.amount) }))} />
        </Panel>
        <Panel title="Accounts by role">
          <BarList items={data.users_by_role.map((u) => ({ label: u.label, value: u.count }))} />
        </Panel>
      </div>

      <div className="dash-grid">
        <Panel title="Recent payments">
          <div className="table-wrap">
            <table className="data-table">
              <thead><tr><th>Transaction</th><th>Payer</th><th>For</th><th className="num">Amount</th><th>Status</th></tr></thead>
              <tbody>
                {data.recent_payments.map((p) => (
                  <tr key={p.id}>
                    <td><code>{p.transaction_id}</code><div className="small muted">{formatDateTime(p.created_at)} · {p.gateway}</div></td>
                    <td>{p.payer_name}</td>
                    <td className="small">{p.description}</td>
                    <td className="num"><strong>{formatINR(p.amount)}</strong><div className="small muted">{METHOD_LABEL[p.method] || "—"}</div></td>
                    <td><span className={`status status-${p.status}`}>{STATUS_LABELS[p.status]}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
        <div className="stack-gap">
          <Panel title="Top-rated doctors">
            <ul className="simple-list">
              {data.top_doctors.map((d) => (
                <li key={d.id}>
                  <div><strong>{d.name}</strong><div className="small muted">{d.specialty} · {d.hospital}</div></div>
                  <span className="rating"><Icon name="star" size={12} /> {d.rating} <span className="muted">({d.review_count})</span></span>
                </li>
              ))}
            </ul>
          </Panel>
          <Panel title="Patients with pre-existing conditions">
            <BarList items={data.condition_prevalence.filter((c) => c.count > 0).map((c) => ({ label: c.label, value: c.count }))} emptyText="No conditions recorded yet" />
          </Panel>
        </div>
      </div>

      <Panel
        title="All accounts"
        action={
          <div className="row-gap">
            <label className="field-icon compact">
              <Icon name="search" size={16} />
              <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search name or username" />
            </label>
            <select className="compact-select" value={role} onChange={(e) => setRole(e.target.value)} aria-label="Filter by role">
              <option value="">All roles</option>
              {Object.entries(ROLE_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </div>
        }
      >
        {users === null ? <Skeleton count={1} /> : (
          <div className="table-wrap">
            <table className="data-table">
              <thead><tr><th>User</th><th>Role</th><th>Linked to</th><th>Contact</th><th>Last login</th></tr></thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id}>
                    <td><strong>{u.name || u.username}</strong><div className="small muted">@{u.username}</div></td>
                    <td><span className={`role-badge role-${u.role}`}>{u.role_label}</span></td>
                    <td className="small">{u.linked_to || "—"}</td>
                    <td className="small">{u.email}<div className="muted">{u.phone}</div></td>
                    <td className="small muted">{u.last_login ? formatDateTime(u.last_login) : "Never"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>
    </div>
  );
}
