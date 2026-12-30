import { useEffect, useState } from "react";
import api, { errorMessage } from "../../api.js";
import { BarList, DashHeader, Panel, StatCard, StatGrid } from "../../components/DashKit.jsx";
import Icon from "../../components/Icon.jsx";
import Skeleton from "../../components/Skeleton.jsx";
import { useToast } from "../../components/Toast.jsx";
import { STATUS_LABELS, formatDate, formatINR, formatTime } from "../../utils.js";

export default function HospitalDashboard() {
  const toast = useToast();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [edit, setEdit] = useState(null);
  const [saving, setSaving] = useState(false);

  const load = () =>
    api
      .get("/hospital-admin/dashboard/")
      .then((r) => {
        setData(r.data);
        const h = r.data.hospital;
        setEdit({ phone: h.phone, email: h.email, beds: h.beds, emergency_available: h.emergency_available, description: h.description });
      })
      .catch((err) => setError(errorMessage(err)));

  useEffect(() => {
    load();
  }, []);

  const save = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.patch("/hospital-admin/settings/", edit);
      toast("Hospital details updated");
      load();
    } catch (err) {
      toast(errorMessage(err), "error");
    } finally {
      setSaving(false);
    }
  };

  if (error) return <div className="container page"><div className="alert alert-error">{error}</div></div>;
  if (!data) return <div className="container page"><Skeleton count={3} /></div>;

  const { hospital, stats } = data;

  return (
    <div className="container page">
      <DashHeader eyebrow="Hospital dashboard" title={hospital.name} subtitle={hospital.address}>
        <span className="pill big-pill"><Icon name="heart" size={15} /> {hospital.followers} followers</span>
      </DashHeader>

      <StatGrid>
        <StatCard icon="stethoscope" label="Doctors" value={stats.doctors} />
        <StatCard icon="calendar" label="Bookings today" value={stats.today} tone="blue" />
        <StatCard icon="clock" label="Upcoming" value={stats.upcoming} tone="blue" />
        <StatCard icon="check" label="Completed this month" value={stats.completed_month} tone="green" />
        <StatCard icon="rupee" label="Revenue this month" value={formatINR(stats.revenue_month)} hint={`${formatINR(stats.revenue_total)} all time`} tone="amber" />
        <StatCard icon="star" label={`Avg doctor rating · ${stats.reviews} reviews`} value={stats.avg_doctor_rating ? `★ ${stats.avg_doctor_rating}` : "—"} tone="green" />
      </StatGrid>

      <Panel title="Doctor performance">
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Doctor</th>
                <th>Rating</th>
                <th className="num">Booked</th>
                <th className="num">Completed</th>
                <th className="num">Upcoming</th>
                <th className="num">Fee</th>
                <th className="num">Revenue</th>
              </tr>
            </thead>
            <tbody>
              {data.doctors.map((d) => (
                <tr key={d.id}>
                  <td>
                    <strong>{d.name}</strong>
                    <div className="small muted">{d.specialty} · {d.available_days.replace(/,/g, ", ")}</div>
                  </td>
                  <td>{d.review_count ? <span className="rating"><Icon name="star" size={12} /> {d.rating}</span> : "—"} <span className="small muted">{d.review_count}</span></td>
                  <td className="num">{d.booked}</td>
                  <td className="num">{d.completed}</td>
                  <td className="num">{d.upcoming}</td>
                  <td className="num">{formatINR(d.fee)}</td>
                  <td className="num"><strong>{formatINR(d.revenue)}</strong></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      <div className="dash-grid">
        <Panel title="Recent & upcoming appointments">
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>When</th>
                  <th>Patient</th>
                  <th>Doctor</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_appointments.map((a) => (
                  <tr key={a.id}>
                    <td>
                      {formatDate(a.date).split(",").slice(0, 2).join(",")}
                      <div className="small muted">{formatTime(a.time)}</div>
                    </td>
                    <td>
                      {a.patient.name}
                      <div className="small muted">{a.patient.conditions.slice(0, 2).join(", ")}</div>
                    </td>
                    <td>
                      {a.doctor_name}
                      <div className="small muted">{a.specialty_name}</div>
                    </td>
                    <td><span className={`status status-${a.status}`}>{STATUS_LABELS[a.status]}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>

        <div className="stack-gap">
          <Panel title="Bookings by speciality">
            <BarList items={data.specialty_mix.map((s) => ({ label: s.name, value: s.count }))} />
          </Panel>

          <Panel title="Hospital details">
            <form className="form" onSubmit={save}>
              <div className="form-row">
                <div>
                  <label htmlFor="h-phone">Phone</label>
                  <input id="h-phone" value={edit.phone} onChange={(e) => setEdit({ ...edit, phone: e.target.value })} />
                </div>
                <div>
                  <label htmlFor="h-beds">Beds</label>
                  <input id="h-beds" type="number" min="0" value={edit.beds} onChange={(e) => setEdit({ ...edit, beds: e.target.value })} />
                </div>
              </div>
              <label htmlFor="h-email">Email</label>
              <input id="h-email" type="email" value={edit.email} onChange={(e) => setEdit({ ...edit, email: e.target.value })} />
              <label className="switch-row">
                <input type="checkbox" checked={edit.emergency_available} onChange={(e) => setEdit({ ...edit, emergency_available: e.target.checked })} />
                <span className="switch" />
                24x7 emergency available
              </label>
              <label htmlFor="h-desc">Description</label>
              <textarea id="h-desc" rows={3} value={edit.description} onChange={(e) => setEdit({ ...edit, description: e.target.value })} />
              <div className="form-actions">
                <button className="btn btn-primary btn-sm" disabled={saving}>{saving ? "Saving…" : "Save"}</button>
              </div>
            </form>
          </Panel>
        </div>
      </div>
    </div>
  );
}
