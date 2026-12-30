import { Link, Route, Routes } from "react-router-dom";
import Icon from "./components/Icon.jsx";
import { useAuth } from "./context/AuthContext.jsx";
import { ROLE_HOME } from "./utils.js";
import Navbar from "./components/Navbar.jsx";
import ProtectedRoute from "./components/ProtectedRoute.jsx";
import RoleRoute from "./components/RoleRoute.jsx";
import ScrollToTop from "./components/ScrollToTop.jsx";
import SiriWidget from "./components/siri/SiriWidget.jsx";
import Home from "./pages/Home.jsx";
import Login from "./pages/Login.jsx";
import Register from "./pages/Register.jsx";
import Doctors from "./pages/Doctors.jsx";
import DoctorDetail from "./pages/DoctorDetail.jsx";
import Hospitals from "./pages/Hospitals.jsx";
import HospitalDetail from "./pages/HospitalDetail.jsx";
import Medicines from "./pages/Medicines.jsx";
import MedicineDetail from "./pages/MedicineDetail.jsx";
import Prescription from "./pages/patient/Prescription.jsx";
import Cart from "./pages/Cart.jsx";
import Payment from "./pages/Payment.jsx";
import MyAppointments from "./pages/MyAppointments.jsx";
import MyOrders from "./pages/MyOrders.jsx";
import Following from "./pages/Following.jsx";
import Profile from "./pages/Profile.jsx";
import NotFound from "./pages/NotFound.jsx";
import PatientDashboard from "./pages/patient/PatientDashboard.jsx";
import HealthProfile from "./pages/patient/HealthProfile.jsx";
import Feedback from "./pages/patient/Feedback.jsx";
import DoctorDashboard from "./pages/doctor/DoctorDashboard.jsx";
import Consultation from "./pages/doctor/Consultation.jsx";
import DoctorSettings from "./pages/doctor/DoctorSettings.jsx";
import HospitalDashboard from "./pages/hospital/HospitalDashboard.jsx";
import StoreDashboard from "./pages/store/StoreDashboard.jsx";
import AdminDashboard from "./pages/admin/AdminDashboard.jsx";

const P = ["patient"];

export default function App() {
  const { user } = useAuth();
  const isStaff = user && user.role !== "patient";
  return (
    <div className="app-shell">
      <ScrollToTop />
      <Navbar />
      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/doctors" element={<Doctors />} />
          <Route path="/doctors/:id" element={<DoctorDetail />} />
          <Route path="/hospitals" element={<Hospitals />} />
          <Route path="/hospitals/:id" element={<HospitalDetail />} />
          <Route path="/medicines" element={<Medicines />} />
          <Route path="/medicines/:id" element={<MedicineDetail />} />
          {/* Patient */}
          <Route path="/dashboard" element={<RoleRoute roles={P}><PatientDashboard /></RoleRoute>} />
          <Route path="/health-profile" element={<RoleRoute roles={P}><HealthProfile /></RoleRoute>} />
          <Route path="/cart" element={<RoleRoute roles={P}><Cart /></RoleRoute>} />
          <Route path="/pay/:id" element={<RoleRoute roles={P}><Payment /></RoleRoute>} />
          <Route path="/appointments" element={<RoleRoute roles={P}><MyAppointments /></RoleRoute>} />
          <Route path="/appointments/:id/prescription" element={<RoleRoute roles={P}><Prescription /></RoleRoute>} />
          <Route path="/appointments/:id/feedback" element={<RoleRoute roles={P}><Feedback /></RoleRoute>} />
          <Route path="/orders" element={<RoleRoute roles={P}><MyOrders /></RoleRoute>} />
          <Route path="/following" element={<RoleRoute roles={P}><Following /></RoleRoute>} />
          {/* Doctor */}
          <Route path="/doctor" element={<RoleRoute roles={["doctor"]}><DoctorDashboard /></RoleRoute>} />
          <Route path="/doctor/appointments/:id" element={<RoleRoute roles={["doctor"]}><Consultation /></RoleRoute>} />
          <Route path="/doctor/settings" element={<RoleRoute roles={["doctor"]}><DoctorSettings /></RoleRoute>} />
          {/* Hospital admin, pharmacy store, platform admin */}
          <Route path="/hospital" element={<RoleRoute roles={["hospital_admin"]}><HospitalDashboard /></RoleRoute>} />
          <Route path="/store" element={<RoleRoute roles={["pharmacist"]}><StoreDashboard /></RoleRoute>} />
          <Route path="/admin-panel" element={<RoleRoute roles={["admin"]}><AdminDashboard /></RoleRoute>} />
          {/* Any logged-in user */}
          <Route path="/profile" element={<ProtectedRoute><Profile /></ProtectedRoute>} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>

      <footer className="footer">
        <div className="container footer-grid">
          <div>
            <Link to="/" className="brand brand-sm">
              <span className="brand-mark">
                <Icon name="plus" size={14} stroke={3} />
              </span>
              <span className="brand-text">
                Medi<b>Book</b>
              </span>
            </Link>
            <p className="small muted">Doctors, hospitals and medicines in one place.</p>
          </div>
          <div className="footer-links">
            <strong>Explore</strong>
            <Link to="/doctors">Find doctors</Link>
            <Link to="/hospitals">Hospitals</Link>
            <Link to="/medicines">Pharmacy</Link>
          </div>
          <div className="footer-links">
            <strong>Your account</strong>
            {isStaff ? (
              <>
                <Link to={ROLE_HOME[user.role]}>Dashboard</Link>
                <Link to="/profile">Account settings</Link>
              </>
            ) : (
              <>
                <Link to="/appointments">Appointments</Link>
                <Link to="/orders">Orders</Link>
                <Link to="/health-profile">Health profile</Link>
              </>
            )}
          </div>
        </div>
        <div className="container footer-note small muted">
          © {new Date().getFullYear()} MediBook · Student project · Payments run in test mode, no real money is charged.
        </div>
      </footer>
      <SiriWidget />
    </div>
  );
}
