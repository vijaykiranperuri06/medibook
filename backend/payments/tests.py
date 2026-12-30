import hashlib
import hmac
import json
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from appointments.models import Appointment
from hospitals.models import Doctor
from payments.models import Payment
from pharmacy.models import Medicine

User = get_user_model()
TEST_SECRET = "test_secret_123"
WEBHOOK_SECRET = "whsec_test"


def sign(order_id, payment_id, secret=TEST_SECRET):
    return hmac.new(secret.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()


class BaseCase(APITestCase):
    def setUp(self):
        call_command("seed_data", verbosity=0)
        self.patient = User.objects.create_user("tester", "t@example.com", "Strong@Pass123", role="patient")
        self.client.force_authenticate(self.patient)

    def book(self, doctor=None):
        doctor = doctor or Doctor.objects.get(name="Dr. Ananya Rao")
        day = timezone.localdate() + timedelta(days=1)
        while not doctor.works_on(day):
            day += timedelta(days=1)
        for slot in doctor.all_slots():
            res = self.client.post("/api/appointments/", {"doctor": doctor.id, "date": day, "time": slot.strftime("%H:%M")})
            if res.status_code == 201:
                return res.data
        self.fail("no free slot")


@override_settings(RAZORPAY_KEY_ID="", RAZORPAY_KEY_SECRET="")
class SimulatedGatewayTests(BaseCase):
    def test_book_and_pay_appointment(self):
        appt = self.book()
        pay = self.client.post("/api/payments/", {"purpose": "appointment", "object_id": appt["id"]})
        self.assertEqual(pay.data["gateway"], "simulated")
        self.assertIsNone(pay.data["checkout"])

        failed = self.client.post(f"/api/payments/{pay.data['id']}/confirm/", {"method": "upi", "outcome": "failure"})
        self.assertEqual(failed.data["status"], "failed")
        ok = self.client.post(f"/api/payments/{pay.data['id']}/confirm/", {"method": "upi"})
        self.assertEqual(ok.data["status"], "success")
        self.assertEqual(Appointment.objects.get(pk=appt["id"]).status, "confirmed")

    def test_double_booking_blocked(self):
        appt = self.book()
        res = self.client.post("/api/appointments/", {"doctor": appt["doctor"], "date": appt["date"], "time": appt["time"]})
        self.assertEqual(res.status_code, 400)

    def test_medicine_order_cod_cancel_restores_stock(self):
        med = Medicine.objects.filter(stock__gte=20).first()
        start = med.stock
        self.client.post("/api/cart/", {"medicine_id": med.id, "quantity": 3})
        order = self.client.post("/api/orders/checkout/", {"address": "1 Test Street"})
        self.assertEqual(order.status_code, 201)
        pay = self.client.post("/api/payments/", {"purpose": "order", "object_id": order.data["id"]})
        self.assertEqual(self.client.post(f"/api/payments/{pay.data['id']}/confirm/", {"method": "cod"}).data["status"], "cod_pending")
        self.client.post(f"/api/orders/{order.data['id']}/cancel/")
        med.refresh_from_db()
        self.assertEqual(med.stock, start)

    def test_staff_accounts_cannot_book(self):
        self.client.force_authenticate(User.objects.get(username="dr.vikram"))
        doctor = Doctor.objects.first()
        res = self.client.post("/api/appointments/", {"doctor": doctor.id, "date": timezone.localdate(), "time": "09:00"})
        self.assertEqual(res.status_code, 403)


@override_settings(RAZORPAY_KEY_ID="rzp_test_dummy", RAZORPAY_KEY_SECRET=TEST_SECRET, RAZORPAY_WEBHOOK_SECRET=WEBHOOK_SECRET)
class RazorpayGatewayTests(BaseCase):
    def start_payment(self):
        appt = self.book()
        with mock.patch("payments.razorpay_client.create_order", return_value={"id": "order_TEST123"}) as create:
            pay = self.client.post("/api/payments/", {"purpose": "appointment", "object_id": appt["id"]})
        self.assertEqual(pay.status_code, 201, pay.data)
        create.assert_called_once()
        return appt, pay.data

    def test_checkout_options_expose_only_public_key(self):
        _, pay = self.start_payment()
        self.assertEqual(pay["gateway"], "razorpay")
        self.assertEqual(pay["checkout"]["key"], "rzp_test_dummy")
        self.assertEqual(pay["checkout"]["order_id"], "order_TEST123")
        self.assertEqual(pay["checkout"]["amount"], int(float(pay["amount"]) * 100))
        self.assertNotIn(TEST_SECRET, json.dumps(pay))

    def test_valid_signature_marks_paid(self):
        appt, pay = self.start_payment()
        body = {"razorpay_order_id": "order_TEST123", "razorpay_payment_id": "pay_ABC",
                "razorpay_signature": sign("order_TEST123", "pay_ABC")}
        with mock.patch("payments.razorpay_client.fetch_payment", return_value={"method": "upi"}):
            res = self.client.post(f"/api/payments/{pay['id']}/verify/", body)
        self.assertEqual(res.status_code, 200, res.data)
        self.assertEqual(res.data["status"], "success")
        self.assertEqual(res.data["method"], "upi")
        self.assertEqual(Appointment.objects.get(pk=appt["id"]).status, "confirmed")

    def test_tampered_signature_rejected(self):
        appt, pay = self.start_payment()
        body = {"razorpay_order_id": "order_TEST123", "razorpay_payment_id": "pay_ABC", "razorpay_signature": "forged"}
        res = self.client.post(f"/api/payments/{pay['id']}/verify/", body)
        self.assertEqual(res.status_code, 400)
        self.assertEqual(Appointment.objects.get(pk=appt["id"]).status, "pending_payment")

    def test_simulated_confirm_blocked_when_razorpay_enabled(self):
        _, pay = self.start_payment()
        res = self.client.post(f"/api/payments/{pay['id']}/confirm/", {"method": "upi", "outcome": "success"})
        self.assertEqual(res.status_code, 400)
        self.assertEqual(Payment.objects.get(pk=pay["id"]).status, "created")

    def test_webhook_marks_paid_and_rejects_bad_signature(self):
        appt, pay = self.start_payment()
        event = {"event": "payment.captured", "payload": {"payment": {"entity": {"id": "pay_WH", "order_id": "order_TEST123", "method": "card"}}}}
        raw = json.dumps(event).encode()
        bad = self.client.post("/api/payments/razorpay/webhook/", raw, content_type="application/json", HTTP_X_RAZORPAY_SIGNATURE="nope")
        self.assertEqual(bad.status_code, 400)
        good_sig = hmac.new(WEBHOOK_SECRET.encode(), raw, hashlib.sha256).hexdigest()
        ok = self.client.post("/api/payments/razorpay/webhook/", raw, content_type="application/json", HTTP_X_RAZORPAY_SIGNATURE=good_sig)
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(Payment.objects.get(pk=pay["id"]).status, "success")
        self.assertEqual(Appointment.objects.get(pk=appt["id"]).status, "confirmed")

    def test_cancel_refunds_through_razorpay(self):
        appt, pay = self.start_payment()
        body = {"razorpay_order_id": "order_TEST123", "razorpay_payment_id": "pay_R", "razorpay_signature": sign("order_TEST123", "pay_R")}
        with mock.patch("payments.razorpay_client.fetch_payment", return_value={"method": "card"}):
            self.client.post(f"/api/payments/{pay['id']}/verify/", body)
        with mock.patch("payments.razorpay_client.refund", return_value={"id": "rfnd_1"}) as refund:
            self.client.post(f"/api/appointments/{appt['id']}/cancel/")
        refund.assert_called_once_with("pay_R")
        self.assertEqual(Payment.objects.get(pk=pay["id"]).status, "refunded")


@override_settings(RAZORPAY_KEY_ID="", RAZORPAY_KEY_SECRET="")
class ConsultationAndFeedbackTests(BaseCase):
    def test_full_flow_book_consult_review_updates_rating(self):
        doctor = Doctor.objects.get(name="Dr. Ananya Rao")
        appt = self.book(doctor)
        pay = self.client.post("/api/payments/", {"purpose": "appointment", "object_id": appt["id"]})
        self.client.post(f"/api/payments/{pay.data['id']}/confirm/", {"method": "upi"})

        # Patient cannot review before the consultation is completed
        self.assertEqual(self.client.post(f"/api/appointments/{appt['id']}/review/", {}).status_code, 400)

        # Doctor sees the patient's health profile and completes the consultation
        self.client.force_authenticate(doctor.user)
        self.client.patch("/api/doctor/settings/", {"about": "Updated"}, format="json")
        detail = self.client.get(f"/api/doctor/appointments/{appt['id']}/")
        self.assertEqual(detail.status_code, 200)
        self.assertIn("health_profile", detail.data)
        done = self.client.post(f"/api/doctor/appointments/{appt['id']}/complete/",
                                {"diagnosis": "Viral fever", "prescription": "Paracetamol 650", "doctor_notes": "Rest"})
        self.assertEqual(done.data["status"], "completed")

        # Patient leaves feedback -> doctor rating recalculated
        self.client.force_authenticate(self.patient)
        before = Doctor.objects.get(pk=doctor.pk).review_count
        res = self.client.post(f"/api/appointments/{appt['id']}/review/", {
            "rating": 1, "explanation_rating": 2, "wait_time_rating": 1, "facility_rating": 2,
            "would_recommend": False, "comment": "Long wait"})
        self.assertEqual(res.status_code, 201, res.data)
        doctor.refresh_from_db()
        self.assertEqual(doctor.review_count, before + 1)
        avg = sum(r.rating for r in doctor.reviews.all()) / doctor.review_count
        self.assertEqual(float(doctor.rating), round(avg, 1))
        # Only one review per visit
        self.assertEqual(self.client.post(f"/api/appointments/{appt['id']}/review/", res.data["review"]).status_code, 400)

    def test_doctor_cannot_open_another_doctors_appointment(self):
        appt = self.book(Doctor.objects.get(name="Dr. Ananya Rao"))
        self.client.force_authenticate(User.objects.get(username="dr.vikram"))
        self.assertEqual(self.client.get(f"/api/doctor/appointments/{appt['id']}/").status_code, 404)

    def test_health_profile_save(self):
        res = self.client.patch("/api/patient/health-profile/", {
            "diabetes": True, "thyroid": True, "blood_group": "O+", "height_cm": 170, "weight_kg": "70",
            "date_of_birth": "1990-01-01", "allergies": "Penicillin"}, format="json")
        self.assertEqual(res.status_code, 200, res.data)
        self.assertIn("Diabetes (Sugar)", res.data["conditions"])
        self.assertEqual(res.data["bmi"], 24.2)


class RoleDashboardTests(APITestCase):
    def setUp(self):
        call_command("seed_data", verbosity=0)

    def login(self, username):
        self.client.force_authenticate(User.objects.get(username=username))

    def test_each_role_sees_only_its_dashboard(self):
        cases = {
            "demo": "/api/patient/dashboard/",
            "dr.vikram": "/api/doctor/dashboard/",
            "carewell.admin": "/api/hospital-admin/dashboard/",
            "pharmacy": "/api/store/dashboard/",
            "admin": "/api/platform/dashboard/",
        }
        for user, own in cases.items():
            self.login(user)
            self.assertEqual(self.client.get(own).status_code, 200, f"{user} -> {own}")
            for other_user, other in cases.items():
                if other_user != user:
                    self.assertEqual(self.client.get(other).status_code, 403, f"{user} must not open {other}")

    def test_demo_patient_has_feedback_pending(self):
        self.login("demo")
        data = self.client.get("/api/patient/dashboard/").data
        self.assertGreaterEqual(data["stats"]["pending_feedback"], 1)
        self.assertIn("Diabetes (Sugar)", data["health"]["conditions"])

    def test_hospital_admin_sees_only_own_doctors(self):
        self.login("carewell.admin")
        data = self.client.get("/api/hospital-admin/dashboard/").data
        names = {d["name"] for d in data["doctors"]}
        self.assertIn("Dr. Vikram Reddy", names)
        self.assertNotIn("Dr. Priya Nair", names)

    def test_store_moves_order_and_collects_cod(self):
        self.login("pharmacy")
        placed = self.client.get("/api/store/orders/?status=placed").data
        cod = next(o for o in placed if o["payment_method"] == "cod")
        self.assertEqual(self.client.post(f"/api/store/orders/{cod['id']}/status/", {"status": "delivered"}).status_code, 400)
        self.client.post(f"/api/store/orders/{cod['id']}/status/", {"status": "shipped"})
        res = self.client.post(f"/api/store/orders/{cod['id']}/status/", {"status": "delivered"})
        self.assertEqual(res.data["status"], "delivered")
        self.assertEqual(res.data["payment_status"], "success")

    def test_store_inventory_validation(self):
        self.login("pharmacy")
        med = Medicine.objects.first()
        self.assertEqual(self.client.patch(f"/api/store/inventory/{med.id}/", {"stock": 55}, format="json").data["stock"], 55)
        self.assertEqual(self.client.patch(f"/api/store/inventory/{med.id}/", {"price": "9999"}, format="json").status_code, 400)
