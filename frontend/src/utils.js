export function formatINR(value) {
  const n = Number(value || 0);
  return "₹" + n.toLocaleString("en-IN", { minimumFractionDigits: 0, maximumFractionDigits: 2 });
}

// "14:30" -> "2:30 PM"
export function formatTime(hhmm) {
  if (!hhmm) return "";
  const [h, m] = hhmm.split(":").map(Number);
  const suffix = h >= 12 ? "PM" : "AM";
  const hour = h % 12 === 0 ? 12 : h % 12;
  return `${hour}:${String(m).padStart(2, "0")} ${suffix}`;
}

// "2026-12-21" -> "Mon, 21 Dec 2026"
export function formatDate(iso) {
  if (!iso) return "";
  const d = new Date(iso.length === 10 ? `${iso}T00:00:00` : iso);
  return d.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", year: "numeric" });
}

export function initials(name = "") {
  return name
    .replace(/^Dr\.?\s*/i, "")
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0].toUpperCase())
    .join("");
}

// Local date as YYYY-MM-DD (not UTC, so it matches the user's calendar)
export function toISODate(d) {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

export const STATUS_LABELS = {
  pending_payment: "Payment pending",
  confirmed: "Confirmed",
  completed: "Completed",
  cancelled: "Cancelled",
  no_show: "No-show",
  placed: "Order placed",
  shipped: "Shipped",
  delivered: "Delivered",
  // payments
  created: "Awaiting payment",
  success: "Paid",
  failed: "Failed",
  cod_pending: "Pay on delivery",
  refunded: "Refunded",
  refund_pending: "Refund pending",
};

// Where each kind of account lands after logging in
export const ROLE_HOME = {
  patient: "/dashboard",
  doctor: "/doctor",
  hospital_admin: "/hospital",
  pharmacist: "/store",
  admin: "/admin-panel",
};

export const ROLE_LABELS = {
  patient: "Patient",
  doctor: "Doctor",
  hospital_admin: "Hospital admin",
  pharmacist: "Pharmacy store",
  admin: "Platform admin",
};

export function formatDateTime(iso) {
  if (!iso) return "";
  return new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
}

export function greeting() {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
}

// Practo-style availability label: "Available today" / "Available tomorrow" / "Next available Wed, 23 Dec"
export function availabilityLabel(iso) {
  if (!iso) return { text: "No slots in the next 2 weeks", tone: "muted" };
  const today = toISODate(new Date());
  const t = new Date();
  t.setDate(t.getDate() + 1);
  if (iso === today) return { text: "Available today", tone: "green" };
  if (iso === toISODate(t)) return { text: "Available tomorrow", tone: "blue" };
  const d = new Date(`${iso}T00:00:00`);
  return { text: `Next available ${d.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" })}`, tone: "muted" };
}

// 1mg-style delivery estimate: 2 days from today (3 after 6 pm)
export function deliveryEstimate(now = new Date()) {
  const d = new Date(now);
  d.setDate(d.getDate() + (now.getHours() >= 18 ? 3 : 2));
  return d.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" });
}
