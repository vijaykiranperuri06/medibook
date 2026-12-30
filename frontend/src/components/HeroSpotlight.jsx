import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api.js";
import { deliveryEstimate, formatINR, initials } from "../utils.js";
import Icon from "./Icon.jsx";

const SLIDE_MS = 6000;
const TIP_MS = 5000;

// Short, general wellness tips (not medical advice)
export const HEALTH_TIPS = [
  { icon: "💧", text: "Sip water through the day, and a little more in hot weather or after exercise." },
  { icon: "😴", text: "Most adults need 7–9 hours of sleep. Keep a regular bedtime, even on weekends." },
  { icon: "🚶", text: "Aim for 30 minutes of brisk walking on most days. Short walks add up too." },
  { icon: "🧼", text: "Wash your hands with soap for 20 seconds before eating and after travel." },
  { icon: "🥗", text: "Fill half your plate with vegetables and fruit, and go easy on salt and sugar." },
  { icon: "🩺", text: "Get your blood pressure and sugar checked regularly, even if you feel fine." },
  { icon: "👀", text: "Working on a screen? Every 20 minutes, look 20 feet away for 20 seconds." },
  { icon: "💊", text: "Don't stop or change prescribed medicines without asking your doctor first." },
];

const prefersReducedMotion = () => typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

// Hook: index that advances on a timer, pausable
function useRotation(count, ms, paused) {
  const [index, setIndex] = useState(0);
  const [tick, setTick] = useState(0); // restarts the progress bar
  useEffect(() => {
    if (paused || count < 2 || prefersReducedMotion()) return undefined;
    const t = setTimeout(() => {
      setIndex((i) => (i + 1) % count);
      setTick((k) => k + 1);
    }, ms);
    return () => clearTimeout(t);
  }, [index, tick, paused, count, ms]);
  const go = useCallback(
    (i) => {
      setIndex(((i % count) + count) % count);
      setTick((k) => k + 1);
    },
    [count]
  );
  return [Math.min(index, Math.max(count - 1, 0)), go, tick];
}

function TopDoctorsSlide({ doctors }) {
  return (
    <div className="hs-slide hs-doctors">
      <div className="hs-title">
        <strong>Top rated doctors</strong>
        <Link to="/doctors?sort=rating" className="hs-more">See all <Icon name="chevronRight" size={14} /></Link>
      </div>
      <ul>
        {doctors.map((d) => (
          <li key={d.id}>
            <Link to={`/doctors/${d.id}`} className="hs-doc">
              <span className="avatar avatar-sm">{initials(d.name)}</span>
              <span className="hs-doc-text">
                <strong>{d.name}</strong>
                <span>{d.specialty_name} · {d.experience_years} yrs · {d.hospital_city}</span>
              </span>
              <span className="hs-doc-meta">
                <span className="rating"><Icon name="star" size={12} /> {d.rating}</span>
                {d.recommend_percent != null && <span className="hs-rec"><Icon name="thumb" size={11} /> {d.recommend_percent}%</span>}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

function AdSlide({ ad }) {
  return (
    <Link to={ad.to} className={`hs-slide hs-ad ${ad.theme}`}>
      <span className="hs-ad-tag">Ad · {ad.topic}</span>
      <span className="hs-ad-emoji" aria-hidden="true">{ad.emoji}</span>
      <strong className="hs-ad-title">{ad.title}</strong>
      <span className="hs-ad-text">{ad.text}</span>
      <span className="hs-ad-cta">{ad.cta} <Icon name="chevronRight" size={15} /></span>
    </Link>
  );
}

// Same footprint as the old "featured doctor" card: 380 x 319
export function HeroSpotlight() {
  const [doctors, setDoctors] = useState([]);
  const [categories, setCategories] = useState([]);
  const [medicines, setMedicines] = useState([]);
  const [hover, setHover] = useState(false);
  const [focus, setFocus] = useState(false);

  useEffect(() => {
    api.get("/doctors/", { params: { sort: "rating" } }).then((r) => setDoctors(r.data)).catch(() => {});
    api.get("/medicine-categories/").then((r) => setCategories(r.data)).catch(() => {});
    api.get("/medicines/").then((r) => setMedicines(r.data)).catch(() => {});
  }, []);

  const slides = useMemo(() => {
    const top = doctors.filter((d) => d.review_count > 0).slice(0, 3);
    const minFee = (spec) => {
      const fees = doctors.filter((d) => d.specialty_name === spec).map((d) => Number(d.consultation_fee));
      return fees.length ? formatINR(Math.min(...fees)) : null;
    };
    const cat = (word) => categories.find((c) => c.name.toLowerCase().includes(word));
    const bestOff = (c) => (c ? Math.max(0, ...medicines.filter((m) => m.category === c.id).map((m) => m.discount_percent || 0)) : 0);
    const diabetes = cat("diabet");
    const cold = cat("cold");

    const ads = [
      minFee("Cardiology") && {
        topic: "Heart health", theme: "ad-rose", emoji: "❤️",
        title: "Know your heart numbers",
        text: `BP, cholesterol and ECG reviews with top cardiologists. Consultations from ${minFee("Cardiology")}.`,
        cta: "Book a cardiologist", to: "/doctors?search=Cardiology",
      },
      diabetes && {
        topic: "Diabetes care", theme: "ad-blue", emoji: "🩸",
        title: "Check your sugar at home",
        text: `Glucometers, test strips and diabetes essentials${bestOff(diabetes) ? `, up to ${bestOff(diabetes)}% off` : ""}.`,
        cta: "Shop diabetes care", to: `/medicines?category=${diabetes.id}`,
      },
      cold && {
        topic: "Seasonal care", theme: "ad-teal", emoji: "🤧",
        title: "Cold & cough season",
        text: `Relief for sniffles and sore throats, delivered by ${deliveryEstimate()}.`,
        cta: "Shop cold & flu", to: `/medicines?category=${cold.id}`,
      },
      minFee("Dentistry") && {
        topic: "Dental care", theme: "ad-amber", emoji: "🦷",
        title: "Toothache won't wait",
        text: `Don't ignore tooth pain or bleeding gums. Dental check-ups from ${minFee("Dentistry")}.`,
        cta: "Find a dentist", to: "/doctors?search=Dentistry",
      },
    ].filter(Boolean);

    const list = [];
    if (top.length) list.push({ kind: "doctors", doctors: top });
    ads.forEach((ad, i) => {
      list.push({ kind: "ad", ad });
      if (i === 1 && top.length) list.push({ kind: "doctors", doctors: top }); // doctors appear twice per cycle
    });
    return list;
  }, [doctors, categories, medicines]);

  const [index, go, tick] = useRotation(slides.length, SLIDE_MS, hover || focus);
  const current = slides[index];
  const firstAd = slides.findIndex((s) => s.kind === "ad");
  const firstDocs = slides.findIndex((s) => s.kind === "doctors");
  const paused = hover || focus;

  if (!slides.length) return <div className="float-card main hero-spot hs-loading" aria-hidden="true" />;

  return (
    <section
      className="float-card main hero-spot"
      aria-roledescription="carousel"
      aria-label="Top doctors and health offers"
      onMouseEnter={() => setHover(true)}
      onMouseLeave={() => setHover(false)}
      onFocus={(e) => e.target.matches?.(":focus-visible") && setFocus(true)}
      onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setFocus(false)}
    >
      <div className="hs-head">
        <div className="hs-tabs" role="tablist">
          {firstDocs >= 0 && (
            <button role="tab" aria-selected={current.kind === "doctors"} className={current.kind === "doctors" ? "on" : ""} onClick={() => go(firstDocs)}>
              <Icon name="star" size={13} /> Top rated
            </button>
          )}
          {firstAd >= 0 && (
            <button role="tab" aria-selected={current.kind === "ad"} className={current.kind === "ad" ? "on" : ""} onClick={() => go(current.kind === "ad" ? index : firstAd)}>
              <Icon name="heart" size={13} /> Health spotlight
            </button>
          )}
        </div>
        <div className="hs-arrows">
          <button onClick={() => go(index - 1)} aria-label="Previous"><Icon name="chevronLeft" size={16} /></button>
          <button onClick={() => go(index + 1)} aria-label="Next"><Icon name="chevronRight" size={16} /></button>
        </div>
      </div>

      <div className="hs-body" aria-live={paused ? "polite" : "off"}>
        <div key={`${index}-${tick}`} className="hs-anim">
          {current.kind === "doctors" ? <TopDoctorsSlide doctors={current.doctors} /> : <AdSlide ad={current.ad} />}
        </div>
      </div>

      <div className="hs-dots">
        {slides.map((s, i) => (
          <button key={i} className={`hs-dot ${i === index ? "on" : ""} ${paused ? "paused" : ""}`} onClick={() => go(i)} aria-label={`Slide ${i + 1} of ${slides.length}`}>
            {i === index && <span key={tick} style={{ animationDuration: `${SLIDE_MS}ms` }} />}
          </button>
        ))}
      </div>
    </section>
  );
}

// Same footprint as the old "Free delivery" strip: 380 x 69
export function HealthTipStrip() {
  const [paused, setPaused] = useState(false);
  const [index, go, tick] = useRotation(HEALTH_TIPS.length, TIP_MS, paused);
  const tip = HEALTH_TIPS[index];
  const ref = useRef(null);
  return (
    <button
      ref={ref}
      type="button"
      className="float-card pill-card tip-strip"
      onClick={() => go(index + 1)}
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      aria-label={`Health tip: ${tip.text} Tap for the next tip.`}
    >
      <span className="pc-icon tip-icon"><Icon name="bulb" size={20} /></span>
      <span className="tip-body" key={`${index}-${tick}`}>
        <strong className="small">Health tip {tip.icon}</strong>
        <span className="tip-text">{tip.text}</span>
      </span>
      <span className="tip-count">{index + 1}/{HEALTH_TIPS.length}</span>
    </button>
  );
}
