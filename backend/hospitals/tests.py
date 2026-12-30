from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from appointments.models import Appointment
from hospitals.models import Doctor
from pharmacy.models import Medicine


class ReferenceSiteFeatureTests(TestCase):
    """Practo-style doctor search and 1mg-style medicine pages."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_data", verbosity=0)

    def setUp(self):
        self.client = APIClient()

    def test_sort_by_fee_low_to_high(self):
        fees = [float(d["consultation_fee"]) for d in self.client.get("/api/doctors/?sort=fee_low").data]
        self.assertEqual(fees, sorted(fees))

    def test_sort_by_experience(self):
        years = [d["experience_years"] for d in self.client.get("/api/doctors/?sort=experience").data]
        self.assertEqual(years, sorted(years, reverse=True))

    def test_max_fee_and_min_experience_filters(self):
        data = self.client.get("/api/doctors/?max_fee=700&min_experience=10").data
        self.assertTrue(data)
        for d in data:
            self.assertLessEqual(float(d["consultation_fee"]), 700)
            self.assertGreaterEqual(d["experience_years"], 10)

    def test_doctor_has_recommend_percent_and_next_available(self):
        doctor = Doctor.objects.filter(reviews__isnull=False).first()
        d = self.client.get(f"/api/doctors/{doctor.id}/").data
        self.assertIsNotNone(d["recommend_percent"])
        self.assertTrue(0 <= d["recommend_percent"] <= 100)
        self.assertIn("next_available", d)

    def test_available_today_filter(self):
        today = timezone.localdate().isoformat()
        for d in self.client.get("/api/doctors/?available_today=1").data:
            self.assertEqual(d["next_available"], today)

    def test_fully_booked_day_is_skipped(self):
        doctor = Doctor.objects.first()
        day = doctor.next_available_date()
        if day is None:
            self.skipTest("no free day")
        patient = Appointment.objects.first().patient
        for slot in doctor.all_slots():
            Appointment.objects.get_or_create(doctor=doctor, date=day, time=slot, defaults={"patient": patient, "status": "confirmed", "fee": doctor.consultation_fee})
        self.assertNotEqual(doctor.next_available_date(), day)

    def test_unit_price_and_alternatives(self):
        med = Medicine.objects.get(name="Paracetamol 650 mg Tablet")
        d = self.client.get(f"/api/medicines/{med.id}/").data
        self.assertEqual(d["unit_label"], "tablet")
        self.assertEqual(float(d["unit_price"]), round(28 / 15, 2))
        self.assertEqual(d["alternative_count"], 2)
        alts = self.client.get(f"/api/medicines/{med.id}/alternatives/").data
        self.assertEqual([a["name"] for a in alts], ["Feverex 650 Tablet", "Calmora 650 Tablet"])  # cheapest per tablet first
        self.assertLess(alts[0]["price_diff_percent"], 0)
        self.assertGreater(alts[1]["price_diff_percent"], 0)

    def test_prescription_prefers_the_named_brand(self):
        from assistant.prescription import match_prescription

        names = [m["name"] for m in match_prescription("Paracetamol 650 mg\nCetirizine 10 mg")["matches"]]
        self.assertEqual(names, ["Paracetamol 650 mg Tablet", "Cetirizine 10 mg Tablet"])
