import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api, { errorMessage } from "../../api.js";
import { DashHeader } from "../../components/DashKit.jsx";
import Icon from "../../components/Icon.jsx";
import Skeleton from "../../components/Skeleton.jsx";
import { useToast } from "../../components/Toast.jsx";

const BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"];
const GENDERS = [
  { value: "male", label: "Male" },
  { value: "female", label: "Female" },
  { value: "other", label: "Other" },
];

function bmiInfo(height, weight) {
  const h = Number(height) / 100;
  const w = Number(weight);
  if (!h || !w) return null;
  const bmi = Math.round((w / (h * h)) * 10) / 10;
  const band = bmi < 18.5 ? "Underweight" : bmi < 25 ? "Healthy" : bmi < 30 ? "Overweight" : "Obese";
  return { bmi, band };
}

export default function HealthProfile() {
  const toast = useToast();
  const [params] = useSearchParams();
  const [form, setForm] = useState(null);
  const [conditionFields, setConditionFields] = useState([]);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    api
      .get("/patient/health-profile/")
      .then((r) => {
        const { condition_fields, conditions, completeness, age, bmi, updated_at, ...rest } = r.data;
        setConditionFields(condition_fields);
        setForm({ ...rest, height_cm: rest.height_cm ?? "", weight_kg: rest.weight_kg ?? "", date_of_birth: rest.date_of_birth ?? "" });
      })
      .catch((err) => setError(errorMessage(err)));
  }, []);

  const set = (key, value) => {
    setForm((f) => ({ ...f, [key]: value }));
    setDirty(true);
  };
  const onInput = (e) => set(e.target.name, e.target.value);

  const save = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      const payload = {
        ...form,
        height_cm: form.height_cm === "" ? null : Number(form.height_cm),
        weight_kg: form.weight_kg === "" ? null : form.weight_kg,
        date_of_birth: form.date_of_birth || null,
      };
      await api.patch("/patient/health-profile/", payload);
      setDirty(false);
      toast("Health profile saved");
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  if (error && !form) return <div className="container page"><div className="alert alert-error">{error}</div></div>;
  if (!form) return <div className="container page"><Skeleton count={3} /></div>;

  const bmi = bmiInfo(form.height_cm, form.weight_kg);
  const selectedCount = conditionFields.filter((c) => form[c.key]).length;

  return (
    <div className="container page narrow-wide">
      <DashHeader
        eyebrow="Patient"
        title="Health profile"
        subtitle="Shared only with doctors you book an appointment with, so they can treat you safely."
      >
        <Link to="/dashboard" className="btn btn-ghost">
          <Icon name="arrowLeft" size={18} /> Dashboard
        </Link>
      </DashHeader>

      {params.get("welcome") && (
        <div className="note note-teal">
          <Icon name="shield" size={18} /> Welcome to MediBook! Take two minutes to fill this in. You can update it any time.
        </div>
      )}

      <form onSubmit={save} className="health-form">
        <section className="card form-section">
          <h3><span className="sec-num">1</span> Basic details</h3>
          <div className="form">
            <label>Gender</label>
            <div className="seg-group">
              {GENDERS.map((g) => (
                <button type="button" key={g.value} className={form.gender === g.value ? "active" : ""} onClick={() => set("gender", g.value)}>
                  {g.label}
                </button>
              ))}
            </div>
            <div className="form-row three">
              <div>
                <label htmlFor="date_of_birth">Date of birth</label>
                <input id="date_of_birth" name="date_of_birth" type="date" value={form.date_of_birth} onChange={onInput} />
              </div>
              <div>
                <label htmlFor="phone">Mobile number</label>
                <input id="phone" name="phone" value={form.phone} onChange={onInput} inputMode="numeric" />
              </div>
              <div>
                <label htmlFor="blood_group">Blood group</label>
                <select id="blood_group" name="blood_group" value={form.blood_group} onChange={onInput}>
                  <option value="">Select</option>
                  {BLOOD_GROUPS.map((b) => (
                    <option key={b} value={b}>{b}</option>
                  ))}
                </select>
              </div>
            </div>
            <div className="form-row three">
              <div>
                <label htmlFor="height_cm">Height (cm)</label>
                <input id="height_cm" name="height_cm" type="number" min="50" max="250" value={form.height_cm} onChange={onInput} />
              </div>
              <div>
                <label htmlFor="weight_kg">Weight (kg)</label>
                <input id="weight_kg" name="weight_kg" type="number" step="0.1" min="2" max="400" value={form.weight_kg} onChange={onInput} />
              </div>
              <div>
                <label>BMI</label>
                <div className={`bmi-box ${bmi ? `bmi-${bmi.band.toLowerCase()}` : ""}`}>
                  {bmi ? (
                    <>
                      <strong>{bmi.bmi}</strong> {bmi.band}
                    </>
                  ) : (
                    <span className="muted">Enter height & weight</span>
                  )}
                </div>
              </div>
            </div>
          </div>
        </section>

        <section className="card form-section">
          <h3>
            <span className="sec-num">2</span> Pre-existing conditions
            {selectedCount > 0 && <span className="pill">{selectedCount} selected</span>}
          </h3>
          <p className="small muted">Select every condition you have been diagnosed with.</p>
          <div className="toggle-grid">
            {conditionFields.map((c) => (
              <label key={c.key} className={`toggle-card ${form[c.key] ? "on" : ""}`}>
                <input type="checkbox" checked={!!form[c.key]} onChange={(e) => set(c.key, e.target.checked)} />
                <span className="tc-box">{form[c.key] && <Icon name="check" size={14} stroke={3} />}</span>
                {c.label}
              </label>
            ))}
          </div>
          <div className="form">
            <label htmlFor="other_conditions">Other conditions</label>
            <input id="other_conditions" name="other_conditions" value={form.other_conditions} onChange={onInput} placeholder="e.g. Migraine, PCOS" />
          </div>
        </section>

        <section className="card form-section">
          <h3><span className="sec-num">3</span> Allergies & medicines</h3>
          <div className="form">
            <label htmlFor="allergies">Allergies</label>
            <input id="allergies" name="allergies" value={form.allergies} onChange={onInput} placeholder="Medicines or foods, e.g. Penicillin, peanuts. Leave blank if none" />
            <label htmlFor="current_medications">Medicines you take regularly</label>
            <textarea id="current_medications" name="current_medications" rows={3} value={form.current_medications} onChange={onInput} placeholder="Name, strength and how often, one per line" />
            <label htmlFor="past_surgeries">Past surgeries or hospital stays</label>
            <textarea id="past_surgeries" name="past_surgeries" rows={2} value={form.past_surgeries} onChange={onInput} />
          </div>
        </section>

        <section className="card form-section">
          <h3><span className="sec-num">4</span> Lifestyle & emergency contact</h3>
          <div className="form">
            <div className="form-row">
              <div>
                <label htmlFor="smoking">Smoking</label>
                <select id="smoking" name="smoking" value={form.smoking} onChange={onInput}>
                  <option value="never">Never</option>
                  <option value="former">Former smoker</option>
                  <option value="current">Current smoker</option>
                </select>
              </div>
              <div>
                <label htmlFor="alcohol">Alcohol</label>
                <select id="alcohol" name="alcohol" value={form.alcohol} onChange={onInput}>
                  <option value="never">Never</option>
                  <option value="occasional">Occasionally</option>
                  <option value="regular">Regularly</option>
                </select>
              </div>
            </div>
            <div className="form-row three">
              <div>
                <label htmlFor="emergency_contact_name">Emergency contact name</label>
                <input id="emergency_contact_name" name="emergency_contact_name" value={form.emergency_contact_name} onChange={onInput} />
              </div>
              <div>
                <label htmlFor="emergency_contact_relation">Relationship</label>
                <input id="emergency_contact_relation" name="emergency_contact_relation" value={form.emergency_contact_relation} onChange={onInput} placeholder="e.g. Mother" />
              </div>
              <div>
                <label htmlFor="emergency_contact_phone">Phone</label>
                <input id="emergency_contact_phone" name="emergency_contact_phone" value={form.emergency_contact_phone} onChange={onInput} inputMode="numeric" />
              </div>
            </div>
          </div>
        </section>

        {error && <div className="alert alert-error">{error}</div>}
        <div className={`save-bar ${dirty ? "dirty" : ""}`}>
          <span className="small muted">{dirty ? "You have unsaved changes" : "All changes saved"}</span>
          <button className="btn btn-primary" disabled={saving || !dirty}>
            {saving ? "Saving…" : "Save health profile"}
          </button>
        </div>
      </form>
    </div>
  );
}
