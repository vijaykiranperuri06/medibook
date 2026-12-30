import { useEffect, useRef, useState } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";
import { useCart } from "../context/CartContext.jsx";
import { ROLE_HOME, ROLE_LABELS, initials } from "../utils.js";
import Icon from "./Icon.jsx";

const MAIN_LINKS = [
  { to: "/doctors", label: "Doctors", icon: "stethoscope" },
  { to: "/hospitals", label: "Hospitals", icon: "building" },
  { to: "/medicines", label: "Pharmacy", icon: "pill" },
];

// Account-menu links for each kind of login
const ACCOUNT_LINKS = {
  patient: [
    { to: "/dashboard", label: "My dashboard", icon: "activity" },
    { to: "/health-profile", label: "Health profile", icon: "clipboard" },
    { to: "/appointments", label: "My appointments", icon: "calendar" },
    { to: "/orders", label: "My orders", icon: "bag" },
    { to: "/following", label: "Following", icon: "heart" },
    { to: "/profile", label: "Account settings", icon: "user" },
  ],
  doctor: [
    { to: "/doctor", label: "Doctor dashboard", icon: "activity" },
    { to: "/doctor/settings", label: "Availability & fee", icon: "settings" },
    { to: "/profile", label: "Account settings", icon: "user" },
  ],
  hospital_admin: [
    { to: "/hospital", label: "Hospital dashboard", icon: "activity" },
    { to: "/profile", label: "Account settings", icon: "user" },
  ],
  pharmacist: [
    { to: "/store", label: "Store dashboard", icon: "activity" },
    { to: "/profile", label: "Account settings", icon: "user" },
  ],
  admin: [
    { to: "/admin-panel", label: "Platform dashboard", icon: "activity" },
    { to: "/profile", label: "Account settings", icon: "user" },
  ],
};

export default function Navbar() {
  const { user, logout } = useAuth();
  const { summary } = useCart();
  const navigate = useNavigate();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);
  const [query, setQuery] = useState("");
  const menuRef = useRef(null);

  // Close the account menu when the page changes
  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  // Close the account menu on outside click or Escape
  useEffect(() => {
    if (!menuOpen) return undefined;
    const onClick = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) setMenuOpen(false);
    };
    const onKey = (e) => e.key === "Escape" && setMenuOpen(false);
    document.addEventListener("mousedown", onClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [menuOpen]);

  const onSearch = (e) => {
    e.preventDefault();
    const q = query.trim();
    navigate(q ? `/doctors?search=${encodeURIComponent(q)}` : "/doctors");
    setQuery("");
  };

  const handleLogout = () => {
    logout();
    setMenuOpen(false);
    navigate("/");
  };

  const fullName = user ? `${user.first_name || ""} ${user.last_name || ""}`.trim() : "";
  const displayName = user ? user.first_name || user.username : "";
  const isPatient = !user || user.role === "patient";
  const home = user ? ROLE_HOME[user.role] : "/";
  const accountLinks = user ? ACCOUNT_LINKS[user.role] || ACCOUNT_LINKS.patient : [];

  const bottomLinks = isPatient
    ? [
        { to: user ? "/dashboard" : "/", label: "Home", icon: "home", end: true },
        { to: "/doctors", label: "Doctors", icon: "stethoscope" },
        { to: "/medicines", label: "Pharmacy", icon: "pill" },
        { to: "/appointments", label: "Bookings", icon: "calendar" },
        { to: user ? "/health-profile" : "/login", label: user ? "Health" : "Log in", icon: user ? "clipboard" : "user" },
      ]
    : [
        { to: home, label: "Dashboard", icon: "activity", end: true },
        { to: "/doctors", label: "Doctors", icon: "stethoscope" },
        { to: "/hospitals", label: "Hospitals", icon: "building" },
        { to: "/profile", label: "Account", icon: "user" },
      ];

  return (
    <>
      <header className="topbar">
        <div className="container topbar-inner">
          <Link to="/" className="brand" aria-label="MediBook home">
            <span className="brand-mark">
              <Icon name="plus" size={18} stroke={3} />
            </span>
            <span className="brand-text">
              Medi<b>Book</b>
            </span>
          </Link>

          <nav className="main-nav" aria-label="Main">
            {user && !isPatient && (
              <NavLink to={home} className="main-link main-link-dash">
                <Icon name="activity" size={18} />
                Dashboard
              </NavLink>
            )}
            {user && isPatient && (
              <NavLink to="/dashboard" className="main-link">
                <Icon name="activity" size={18} />
                My health
              </NavLink>
            )}
            {MAIN_LINKS.map((l) => (
              <NavLink key={l.to} to={l.to} className="main-link">
                <Icon name={l.icon} size={18} />
                {l.label}
              </NavLink>
            ))}
          </nav>

          <form className="nav-search" onSubmit={onSearch} role="search">
            <Icon name="search" size={18} />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search doctors or specialities"
              aria-label="Search doctors"
            />
          </form>

          <div className="nav-actions">
            {user ? (
              <>
                {isPatient && (
                  <Link to="/cart" className="icon-btn" aria-label={`Cart, ${summary.count} items`} title="Cart">
                    <Icon name="cart" size={21} />
                    {summary.count > 0 && <span className="dot-badge">{summary.count}</span>}
                  </Link>
                )}

                <div className="account" ref={menuRef}>
                  <button
                    type="button"
                    className={`account-btn ${menuOpen ? "open" : ""}`}
                    onClick={() => setMenuOpen((o) => !o)}
                    aria-expanded={menuOpen}
                    aria-haspopup="menu"
                  >
                    <span className="avatar avatar-xs">{initials(fullName || user.username)}</span>
                    <span className="account-name">{displayName}</span>
                    <Icon name="chevron" size={16} className="chev" />
                  </button>

                  {menuOpen && (
                    <div className="menu" role="menu">
                      <div className="menu-head">
                        <span className="avatar avatar-sm">{initials(fullName || user.username)}</span>
                        <div>
                          <strong>{fullName || user.username}</strong>
                          <span>{user.email || `@${user.username}`}</span>
                          <span className={`role-badge role-${user.role}`}>{ROLE_LABELS[user.role]}</span>
                        </div>
                      </div>
                      {accountLinks.map((l) => (
                        <Link key={l.to} to={l.to} className="menu-item" role="menuitem">
                          <Icon name={l.icon} size={18} />
                          {l.label}
                        </Link>
                      ))}
                      <div className="menu-sep" />
                      <button type="button" className="menu-item danger" role="menuitem" onClick={handleLogout}>
                        <Icon name="logout" size={18} />
                        Log out
                      </button>
                    </div>
                  )}
                </div>
              </>
            ) : (
              <>
                <Link to="/login" className="btn btn-ghost btn-sm">
                  Log in
                </Link>
                <Link to="/register" className="btn btn-primary btn-sm">
                  Sign up
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Phone-only bottom tab bar */}
      <nav className={`bottom-nav cols-${bottomLinks.length}`} aria-label="Quick navigation">
        {bottomLinks.map((l) => (
          <NavLink key={l.label} to={l.to} end={l.end} className="bottom-link">
            <Icon name={l.icon} size={22} />
            <span>{l.label}</span>
          </NavLink>
        ))}
      </nav>
    </>
  );
}
