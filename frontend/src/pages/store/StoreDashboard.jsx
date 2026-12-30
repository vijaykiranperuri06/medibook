import { useCallback, useEffect, useState } from "react";
import api, { errorMessage } from "../../api.js";
import { DashHeader, Panel, StatCard, StatGrid } from "../../components/DashKit.jsx";
import Icon from "../../components/Icon.jsx";
import Skeleton from "../../components/Skeleton.jsx";
import { useToast } from "../../components/Toast.jsx";
import { STATUS_LABELS, formatDateTime, formatINR } from "../../utils.js";

const ORDER_FILTERS = [
  { key: "placed", label: "To pack" },
  { key: "shipped", label: "In transit" },
  { key: "delivered", label: "Delivered" },
  { key: "cancelled", label: "Cancelled" },
  { key: "all", label: "All" },
];
const NEXT_ACTION = { placed: { status: "shipped", label: "Mark as shipped", icon: "truck" }, shipped: { status: "delivered", label: "Mark as delivered", icon: "check" } };
const METHOD_LABEL = { upi: "UPI", card: "Card", netbanking: "Net banking", wallet: "Wallet", cod: "Cash on delivery", emi: "EMI", paylater: "Pay later" };

function OrderCard({ order, onAdvance }) {
  const next = NEXT_ACTION[order.status];
  const isCod = order.payment_method === "cod";
  return (
    <article className="card store-order">
      <div className="order-head">
        <div>
          <strong>Order #{order.id}</strong>
          <div className="small muted">{formatDateTime(order.created_at)}</div>
        </div>
        <div className="row-gap">
          {order.needs_prescription && <span className="tag tag-amber"><Icon name="file" size={13} /> Check Rx</span>}
          <span className={`status status-${order.status}`}>{STATUS_LABELS[order.status]}</span>
        </div>
      </div>
      <div className="store-order-body">
        <div>
          <div className="small muted label-sm">Customer</div>
          <strong>{order.customer.name}</strong>
          <div className="small">{order.phone || order.customer.phone}</div>
          <div className="small muted">{order.address}</div>
        </div>
        <ul className="order-items">
          {order.items.map((it) => (
            <li key={it.id}>
              <span>
                {it.medicine_name} <span className="muted">× {it.quantity}</span>
                {it.requires_prescription && <span className="rx-dot" title="Prescription required">Rx</span>}
              </span>
              <span>{formatINR(it.line_total)}</span>
            </li>
          ))}
          <li className="order-total">
            <span>Total</span>
            <span>{formatINR(order.total)}</span>
          </li>
        </ul>
      </div>
      <div className="order-foot">
        <span className={`pay-badge ${isCod && order.payment_status !== "success" ? "cod" : "paid"}`}>
          <Icon name={isCod ? "cash" : "check"} size={15} />
          {isCod ? (order.payment_status === "success" ? "Cash collected" : `Collect ${formatINR(order.total)} cash`) : `Paid · ${METHOD_LABEL[order.payment_method] || "Online"}`}
        </span>
        {next && (
          <button className="btn btn-primary btn-sm" onClick={() => onAdvance(order, next.status)}>
            <Icon name={next.icon} size={16} /> {next.label}
          </button>
        )}
      </div>
    </article>
  );
}

function InventoryRow({ item, onSave }) {
  const [draft, setDraft] = useState({ stock: item.stock, price: item.price, mrp: item.mrp });
  const changed = Number(draft.stock) !== item.stock || Number(draft.price) !== Number(item.price) || Number(draft.mrp) !== Number(item.mrp);
  const low = item.stock <= 10;
  return (
    <tr className={low ? "row-warn" : ""}>
      <td>
        <strong>{item.name}</strong>
        <div className="small muted">{item.pack_size} · {item.manufacturer}</div>
        {item.requires_prescription && <span className="rx-dot">Rx</span>}
      </td>
      <td className="small">{item.category_name}</td>
      <td><input className="cell-input" type="number" min="0" step="0.5" value={draft.price} onChange={(e) => setDraft({ ...draft, price: e.target.value })} aria-label="Price" /></td>
      <td><input className="cell-input" type="number" min="0" step="0.5" value={draft.mrp} onChange={(e) => setDraft({ ...draft, mrp: e.target.value })} aria-label="MRP" /></td>
      <td>
        <div className="stock-cell">
          <input className="cell-input" type="number" min="0" value={draft.stock} onChange={(e) => setDraft({ ...draft, stock: e.target.value })} aria-label="Stock" />
          {low && <span className="tag tag-red">Low</span>}
        </div>
      </td>
      <td>
        <button className="btn btn-primary btn-sm" disabled={!changed} onClick={() => onSave(item, draft)}>Save</button>
      </td>
    </tr>
  );
}

export default function StoreDashboard() {
  const toast = useToast();
  const [stats, setStats] = useState(null);
  const [tab, setTab] = useState("orders");
  const [filter, setFilter] = useState("placed");
  const [orders, setOrders] = useState(null);
  const [inventory, setInventory] = useState(null);
  const [search, setSearch] = useState("");
  const [lowOnly, setLowOnly] = useState(false);
  const [error, setError] = useState("");

  const loadStats = useCallback(() => api.get("/store/dashboard/").then((r) => setStats(r.data)).catch((err) => setError(errorMessage(err))), []);
  const loadOrders = useCallback(() => {
    setOrders(null);
    api.get("/store/orders/", { params: { status: filter } }).then((r) => setOrders(r.data)).catch((err) => setError(errorMessage(err)));
  }, [filter]);
  const loadInventory = useCallback(() => {
    api.get("/store/inventory/", { params: { search, low: lowOnly ? 1 : undefined } }).then((r) => setInventory(r.data)).catch((err) => setError(errorMessage(err)));
  }, [search, lowOnly]);

  useEffect(() => { loadStats(); }, [loadStats]);
  useEffect(() => { if (tab === "orders") loadOrders(); }, [tab, loadOrders]);
  useEffect(() => { if (tab === "inventory") loadInventory(); }, [tab, loadInventory]);

  const advance = async (order, status) => {
    try {
      await api.post(`/store/orders/${order.id}/status/`, { status });
      toast(`Order #${order.id} marked as ${STATUS_LABELS[status].toLowerCase()}`);
      loadOrders();
      loadStats();
    } catch (err) {
      toast(errorMessage(err), "error");
    }
  };

  const saveItem = async (item, draft) => {
    try {
      await api.patch(`/store/inventory/${item.id}/`, { stock: Number(draft.stock), price: draft.price, mrp: draft.mrp });
      toast(`${item.name} updated`);
      loadInventory();
      loadStats();
    } catch (err) {
      toast(errorMessage(err), "error");
    }
  };

  if (error) return <div className="container page"><div className="alert alert-error">{error}</div></div>;
  if (!stats) return <div className="container page"><Skeleton count={3} /></div>;
  const s = stats.stats;

  return (
    <div className="container page">
      <DashHeader eyebrow="Pharmacy store" title="MediBook Pharmacy" subtitle="Pack, dispatch and deliver orders. Keep stock and prices up to date." />

      <StatGrid>
        <StatCard icon="package" label="Orders to pack" value={s.to_pack} tone="amber" />
        <StatCard icon="truck" label="In transit" value={s.in_transit} tone="blue" />
        <StatCard icon="check" label="Delivered" value={s.delivered} tone="green" />
        <StatCard icon="rupee" label="Sales" value={formatINR(s.revenue)} hint={`${formatINR(s.cod_to_collect)} cash to collect`} />
        <StatCard icon="alert" label="Low-stock items" value={s.low_stock} tone="red" />
      </StatGrid>

      <div className="segmented">
        <button className={tab === "orders" ? "active" : ""} onClick={() => setTab("orders")}>
          <Icon name="package" size={16} /> Orders
        </button>
        <button className={tab === "inventory" ? "active" : ""} onClick={() => setTab("inventory")}>
          <Icon name="pill" size={16} /> Inventory {s.low_stock > 0 && <span className="seg-count warn">{s.low_stock}</span>}
        </button>
      </div>

      {tab === "orders" ? (
        <>
          <div className="chips scroll-chips">
            {ORDER_FILTERS.map((f) => (
              <button key={f.key} className={`chip chip-btn ${filter === f.key ? "active" : ""}`} onClick={() => setFilter(f.key)}>
                {f.label}
              </button>
            ))}
          </div>
          {orders === null ? (
            <Skeleton count={2} />
          ) : orders.length === 0 ? (
            <div className="empty"><Icon name="package" size={28} /><p>No orders here.</p></div>
          ) : (
            <div className="list">
              {orders.map((o) => <OrderCard key={o.id} order={o} onAdvance={advance} />)}
            </div>
          )}
        </>
      ) : (
        <Panel
          title="Inventory"
          action={
            <div className="row-gap">
              <label className="field-icon compact">
                <Icon name="search" size={16} />
                <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search" />
              </label>
              <label className="switch-row">
                <input type="checkbox" checked={lowOnly} onChange={(e) => setLowOnly(e.target.checked)} />
                <span className="switch" /> Low stock only
              </label>
            </div>
          }
        >
          {inventory === null ? (
            <Skeleton count={2} />
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr><th>Medicine</th><th>Category</th><th>Price ₹</th><th>MRP ₹</th><th>Stock</th><th /></tr>
                </thead>
                <tbody>
                  {inventory.map((m) => <InventoryRow key={`${m.id}-${m.stock}-${m.price}`} item={m} onSave={saveItem} />)}
                </tbody>
              </table>
            </div>
          )}
        </Panel>
      )}
    </div>
  );
}
