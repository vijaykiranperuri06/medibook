"""
Fill the database with sample (fictional) data and demo logins for every role.

    python manage.py seed_data          # add sample data (safe to run again)
    python manage.py seed_data --reset  # wipe everything (except superusers you made) and start fresh

Demo logins (also printed at the end):
    Patient        demo / Demo@12345      (also ravi, meena, sara  / Patient@123)
    Doctor         dr.vikram / Doctor@123 (every doctor: dr.<firstname> / Doctor@123)
    Hospital admin carewell.admin / Hospital@123 (every hospital: <firstword>.admin)
    Pharmacy store pharmacy / Pharmacy@123
    Platform admin admin / Admin@123       (also works on /admin/)
"""
import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import HealthProfile
from appointments.models import Appointment, Review
from hospitals.models import Doctor, Hospital, Specialty
from payments.models import Payment
from pharmacy.models import Medicine, MedicineCategory, Order, OrderItem

SPECIALTIES = [
    ("General Physician", "🩺", "Fever, infections, routine check-ups"),
    ("Cardiology", "❤️", "Heart and blood pressure care"),
    ("Dermatology", "🧴", "Skin, hair and nail problems"),
    ("Orthopedics", "🦴", "Bones, joints and sports injuries"),
    ("Pediatrics", "🧸", "Care for babies and children"),
    ("Gynecology", "🌸", "Women's health and pregnancy care"),
    ("Neurology", "🧠", "Brain, nerves and headaches"),
    ("ENT", "👂", "Ear, nose and throat"),
    ("Ophthalmology", "👁️", "Eye care and vision"),
    ("Dentistry", "🦷", "Teeth and oral health"),
]

HOSPITALS = [
    {
        "name": "CareWell Multispeciality Hospital",
        "city": "Hyderabad",
        "address": "Road No. 12, Banjara Hills, Hyderabad 500034",
        "phone": "+91 40 0000 1001",
        "rating": "4.6",
        "beds": 350,
        "established_year": 2004,
        "description": "A 350-bed multispeciality hospital with 24x7 emergency, ICU and diagnostics.",
        "specialties": ["General Physician", "Cardiology", "Orthopedics", "Neurology", "Gynecology"],
    },
    {
        "name": "Sunrise Heart & General Hospital",
        "city": "Hyderabad",
        "address": "Madhapur, HITEC City, Hyderabad 500081",
        "phone": "+91 40 0000 1002",
        "rating": "4.4",
        "beds": 220,
        "established_year": 2011,
        "description": "Known for cardiac care, with a dedicated cath lab and cardiac rehab unit.",
        "specialties": ["Cardiology", "General Physician", "Dermatology"],
    },
    {
        "name": "GreenLeaf Children's & Family Clinic",
        "city": "Bengaluru",
        "address": "100 Feet Road, Indiranagar, Bengaluru 560038",
        "phone": "+91 80 0000 2001",
        "rating": "4.7",
        "beds": 80,
        "established_year": 2015,
        "emergency_available": False,
        "description": "A family clinic focused on paediatrics, women's health and vaccinations.",
        "specialties": ["Pediatrics", "Gynecology", "General Physician"],
    },
    {
        "name": "Lotus Ortho & Spine Centre",
        "city": "Bengaluru",
        "address": "5th Block, Koramangala, Bengaluru 560095",
        "phone": "+91 80 0000 2002",
        "rating": "4.5",
        "beds": 120,
        "established_year": 2009,
        "description": "Joint replacement, spine surgery and sports-injury physiotherapy.",
        "specialties": ["Orthopedics", "Neurology"],
    },
    {
        "name": "Seaside Medical Institute",
        "city": "Mumbai",
        "address": "Hill Road, Bandra West, Mumbai 400050",
        "phone": "+91 22 0000 3001",
        "rating": "4.3",
        "beds": 400,
        "established_year": 1998,
        "description": "A large teaching hospital with all major specialities under one roof.",
        "specialties": ["General Physician", "Cardiology", "Dermatology", "ENT", "Dentistry"],
    },
    {
        "name": "Capital City Hospital",
        "city": "Delhi",
        "address": "Press Enclave Road, Saket, New Delhi 110017",
        "phone": "+91 11 0000 4001",
        "rating": "4.5",
        "beds": 500,
        "established_year": 2001,
        "description": "Tertiary-care hospital with trauma centre and advanced neurology unit.",
        "specialties": ["Neurology", "Cardiology", "Orthopedics", "General Physician"],
    },
    {
        "name": "Marina Eye & ENT Hospital",
        "city": "Chennai",
        "address": "LB Road, Adyar, Chennai 600020",
        "phone": "+91 44 0000 5001",
        "rating": "4.8",
        "beds": 60,
        "established_year": 2007,
        "description": "Specialist hospital for cataract, LASIK, and ear, nose & throat surgery.",
        "specialties": ["Ophthalmology", "ENT", "Dentistry"],
    },
]

WEEKDAYS = "Mon,Tue,Wed,Thu,Fri"
WEEKDAYS_SAT = "Mon,Tue,Wed,Thu,Fri,Sat"
ALL_DAYS = "Mon,Tue,Wed,Thu,Fri,Sat,Sun"

# name, specialty, hospital index, qualification, years, fee, rating, days, start, end
DOCTORS = [
    ("Dr. Ananya Rao", "General Physician", 0, "MBBS, MD (General Medicine)", 12, 600, "4.7", WEEKDAYS_SAT, 9, 14),
    ("Dr. Vikram Reddy", "Cardiology", 0, "MBBS, MD, DM (Cardiology)", 18, 1200, "4.8", WEEKDAYS, 10, 16),
    ("Dr. Sneha Kulkarni", "Gynecology", 0, "MBBS, MS (Obstetrics & Gynaecology)", 10, 800, "4.6", WEEKDAYS_SAT, 11, 17),
    ("Dr. Arjun Menon", "Neurology", 0, "MBBS, MD, DM (Neurology)", 15, 1100, "4.5", WEEKDAYS, 9, 13),
    ("Dr. Farhan Siddiqui", "Cardiology", 1, "MBBS, DNB (Cardiology)", 9, 900, "4.4", WEEKDAYS_SAT, 9, 15),
    ("Dr. Kavya Iyer", "Dermatology", 1, "MBBS, MD (Dermatology)", 7, 700, "4.6", ALL_DAYS, 12, 18),
    ("Dr. Priya Nair", "Pediatrics", 2, "MBBS, MD (Paediatrics)", 11, 650, "4.9", WEEKDAYS_SAT, 9, 13),
    ("Dr. Meera Joshi", "Gynecology", 2, "MBBS, DGO", 14, 750, "4.7", WEEKDAYS, 14, 19),
    ("Dr. Rohan Shetty", "General Physician", 2, "MBBS", 5, 400, "4.3", ALL_DAYS, 8, 12),
    ("Dr. Sanjay Gupta", "Orthopedics", 3, "MBBS, MS (Orthopaedics)", 20, 1000, "4.8", WEEKDAYS, 10, 16),
    ("Dr. Neha Bhat", "Neurology", 3, "MBBS, DNB (Neurology)", 8, 900, "4.4", WEEKDAYS_SAT, 9, 13),
    ("Dr. Aditya Kapoor", "ENT", 4, "MBBS, MS (ENT)", 13, 700, "4.5", WEEKDAYS_SAT, 10, 15),
    ("Dr. Zoya Khan", "Dermatology", 4, "MBBS, MD (Dermatology)", 6, 800, "4.6", WEEKDAYS, 15, 19),
    ("Dr. Rahul Desai", "Dentistry", 4, "BDS, MDS (Endodontics)", 9, 500, "4.5", ALL_DAYS, 10, 18),
    ("Dr. Harpreet Singh", "Cardiology", 5, "MBBS, MD, DM (Cardiology)", 22, 1500, "4.9", WEEKDAYS, 9, 13),
    ("Dr. Ishita Verma", "General Physician", 5, "MBBS, MD (Internal Medicine)", 8, 600, "4.4", WEEKDAYS_SAT, 13, 18),
    ("Dr. Karthik Subramanian", "Ophthalmology", 6, "MBBS, MS (Ophthalmology)", 16, 700, "4.8", WEEKDAYS_SAT, 9, 15),
    ("Dr. Lakshmi Raman", "ENT", 6, "MBBS, DNB (ENT)", 10, 650, "4.6", WEEKDAYS, 10, 16),
]

CATEGORIES = [
    ("Pain Relief", "💊"),
    ("Cold & Flu", "🤧"),
    ("Diabetes Care", "🩸"),
    ("Vitamins & Supplements", "🍊"),
    ("Skin Care", "🧴"),
    ("Digestive Health", "🌿"),
    ("Heart Care", "❤️"),
    ("First Aid", "🩹"),
]

# name, category, manufacturer, composition, pack, price, mrp, stock, rx
MEDICINES = [
    ("Paracetamol 650 mg Tablet", "Pain Relief", "Medilife Generics", "Paracetamol 650 mg", "Strip of 15 tablets", 28, 34, 200, False),
    # Same-composition alternatives (demo brand names) -> "cheaper alternative" on medicine pages
    ("Feverex 650 Tablet", "Pain Relief", "HealWell Labs", "Paracetamol 650 mg", "Strip of 10 tablets", 16, 22, 150, False),
    ("Calmora 650 Tablet", "Pain Relief", "Sanjeevani Pharma", "Paracetamol 650 mg", "Strip of 15 tablets", 31, 36, 90, False),
    ("Allerfree 10 Tablet", "Cold & Flu", "HealWell Labs", "Cetirizine 10 mg", "Strip of 10 tablets", 14, 20, 120, False),
    ("Gastrowell 40 Tablet", "Digestive Health", "HealWell Labs", "Pantoprazole 40 mg", "Strip of 10 tablets", 42, 60, 100, True),
    ("Lipistat 10 Tablet", "Heart Care", "HealWell Labs", "Atorvastatin 10 mg", "Strip of 10 tablets", 39, 55, 80, True),
    ("Ibuprofen 400 mg Tablet", "Pain Relief", "HealWell Labs", "Ibuprofen 400 mg", "Strip of 10 tablets", 22, 30, 150, False),
    ("Pain Relief Gel 30 g", "Pain Relief", "Sanjeevani Pharma", "Diclofenac diethylamine 1.16% w/w", "Tube of 30 g", 95, 115, 80, False),
    ("Cetirizine 10 mg Tablet", "Cold & Flu", "Medilife Generics", "Cetirizine 10 mg", "Strip of 10 tablets", 18, 25, 180, False),
    ("Cough Syrup 100 ml", "Cold & Flu", "HealWell Labs", "Dextromethorphan + Chlorpheniramine", "Bottle of 100 ml", 89, 110, 60, False),
    ("Steam Inhalation Capsules", "Cold & Flu", "Sanjeevani Pharma", "Menthol, Camphor, Eucalyptus oil", "Pack of 10 capsules", 45, 55, 90, False),
    ("Metformin 500 mg Tablet", "Diabetes Care", "Medilife Generics", "Metformin hydrochloride 500 mg", "Strip of 20 tablets", 32, 40, 120, True),
    ("Glucometer Test Strips", "Diabetes Care", "CheckRight Devices", "Blood glucose test strips", "Box of 50 strips", 699, 899, 40, False),
    ("Vitamin D3 60000 IU Capsule", "Vitamins & Supplements", "Sanjeevani Pharma", "Cholecalciferol 60000 IU", "Strip of 4 capsules", 110, 135, 100, False),
    ("Multivitamin Tablets", "Vitamins & Supplements", "HealWell Labs", "Multivitamins + Minerals", "Bottle of 30 tablets", 299, 375, 70, False),
    ("Vitamin C 500 mg Chewable", "Vitamins & Supplements", "Medilife Generics", "Ascorbic acid 500 mg", "Strip of 15 tablets", 49, 60, 130, False),
    ("Calamine Lotion 100 ml", "Skin Care", "Sanjeevani Pharma", "Calamine + Zinc oxide", "Bottle of 100 ml", 85, 99, 75, False),
    ("Moisturising Cream 100 g", "Skin Care", "HealWell Labs", "Ceramides + Glycerin", "Tube of 100 g", 245, 299, 55, False),
    ("ORS Orange Sachet", "Digestive Health", "Medilife Generics", "Oral rehydration salts (WHO formula)", "Pack of 10 sachets", 60, 75, 160, False),
    ("Pantoprazole 40 mg Tablet", "Digestive Health", "Sanjeevani Pharma", "Pantoprazole 40 mg", "Strip of 15 tablets", 75, 98, 110, True),
    ("Antacid Liquid 170 ml", "Digestive Health", "HealWell Labs", "Magnesium hydroxide + Aluminium hydroxide", "Bottle of 170 ml", 99, 120, 85, False),
    ("Atorvastatin 10 mg Tablet", "Heart Care", "Medilife Generics", "Atorvastatin 10 mg", "Strip of 15 tablets", 68, 89, 90, True),
    ("Amlodipine 5 mg Tablet", "Heart Care", "Sanjeevani Pharma", "Amlodipine besylate 5 mg", "Strip of 15 tablets", 35, 46, 95, True),
    ("Antiseptic Liquid 250 ml", "First Aid", "HealWell Labs", "Chloroxylenol 4.8% w/v", "Bottle of 250 ml", 129, 150, 65, False),
    ("Adhesive Bandages", "First Aid", "CheckRight Devices", "Sterile fabric strips", "Pack of 20", 49, 60, 140, False),
    ("Digital Thermometer", "First Aid", "CheckRight Devices", "Digital oral/underarm thermometer", "1 unit", 199, 299, 45, False),
]


PATIENTS = [
    # username, password, first, last, phone, dob, address, health profile
    (
        "demo", "Demo@12345", "Demo", "Patient", "9000000000", date(1990, 6, 15),
        "Flat 101, Sample Residency, Gachibowli, Hyderabad 500032",
        dict(gender="male", blood_group="O+", height_cm=172, weight_kg=Decimal("78.5"), diabetes=True, thyroid=True,
             allergies="Penicillin", current_medications="Metformin 500 mg twice daily\nThyroxine 50 mcg every morning",
             past_surgeries="Appendectomy (2012)", smoking="never", alcohol="occasional",
             emergency_contact_name="Lakshmi Patient", emergency_contact_relation="Mother", emergency_contact_phone="9000000009"),
    ),
    (
        "ravi", "Patient@123", "Ravi", "Kumar", "9000000001", date(1968, 2, 3),
        "12 MG Road, Bengaluru 560001",
        dict(gender="male", blood_group="B+", height_cm=168, weight_kg=Decimal("84"), hypertension=True, high_cholesterol=True,
             current_medications="Amlodipine 5 mg once daily\nAtorvastatin 10 mg at night", smoking="former", alcohol="occasional",
             emergency_contact_name="Sunita Kumar", emergency_contact_relation="Wife", emergency_contact_phone="9000000011"),
    ),
    (
        "meena", "Patient@123", "Meena", "Sharma", "9000000002", date(1985, 11, 21),
        "C-44, Saket, New Delhi 110017",
        dict(gender="female", blood_group="A+", height_cm=158, weight_kg=Decimal("61"), thyroid=True, asthma=True,
             allergies="Dust, Sulfa drugs", current_medications="Levothyroxine 75 mcg\nSalbutamol inhaler as needed",
             emergency_contact_name="Amit Sharma", emergency_contact_relation="Husband", emergency_contact_phone="9000000012"),
    ),
    (
        "sara", "Patient@123", "Sara", "Thomas", "9000000003", date(1999, 4, 9),
        "7 Besant Nagar, Chennai 600090",
        dict(gender="female", blood_group="AB+", height_cm=163, weight_kg=Decimal("55"),
             emergency_contact_name="John Thomas", emergency_contact_relation="Father", emergency_contact_phone="9000000013"),
    ),
]

DIAGNOSES = [
    ("Viral fever", "Paracetamol 650 mg – 1 tablet every 6 hours if fever (max 4/day) – 3 days\nPlenty of fluids, ORS", "Rest for 2 days. Return if fever lasts more than 3 days."),
    ("Seasonal allergic rhinitis", "Cetirizine 10 mg – 1 tablet at night – 5 days\nSaline nasal spray – twice daily", "Avoid dust; use a mask outdoors."),
    ("Mild hypertension – review", "Continue current BP medicine\nReduce salt intake", "Check BP at home daily; follow up in 4 weeks."),
    ("Acid reflux (GERD)", "Pantoprazole 40 mg – before breakfast – 14 days\nAntacid liquid 10 ml after meals if needed", "Avoid late, spicy meals. Follow up in 2 weeks."),
    ("Low back strain", "Ibuprofen 400 mg – after food, twice daily – 5 days\nPain relief gel – local application", "Physiotherapy exercises shared. Avoid lifting heavy weights."),
    ("Routine check-up – stable", "No new medicines", "Repeat blood tests in 6 months."),
]
COMMENTS = {
    5: ["Very patient and explained everything clearly.", "Excellent doctor, felt very comfortable.", "Quick diagnosis and the medicines worked well.", ""],
    4: ["Good consultation, slight wait at the clinic.", "Helpful advice, would visit again.", ""],
    3: ["Consultation was okay but the waiting time was long.", "Average experience."],
}
STORE_STAFF = ("pharmacy", "Pharmacy@123", "Asha", "Pharmacist")


def next_working_day(doctor, start, step=1):
    day = start
    for _ in range(14):
        if doctor.works_on(day):
            return day
        day += timedelta(days=step)
    return start


class Command(BaseCommand):
    help = "Load sample hospitals, doctors, medicines, demo logins for every role and demo activity."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing data first.")

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        rnd = random.Random(42)  # deterministic: same demo data every time

        if options["reset"]:
            Payment.objects.all().delete()
            Review.objects.all().delete()
            Appointment.objects.all().delete()
            Order.objects.all().delete()
            Doctor.objects.all().delete()
            Hospital.objects.all().delete()
            Specialty.objects.all().delete()
            Medicine.objects.all().delete()
            MedicineCategory.objects.all().delete()
            User.objects.filter(is_superuser=False).delete()
            User.objects.filter(username="admin").delete()

        # ---------------- catalogue
        specialties = {}
        for name, icon, desc in SPECIALTIES:
            specialties[name], _ = Specialty.objects.get_or_create(name=name, defaults={"icon": icon, "description": desc})

        hospitals = []
        for data in HOSPITALS:
            data = dict(data)
            spec_names = data.pop("specialties")
            data["rating"] = Decimal(data["rating"])
            hospital, _ = Hospital.objects.get_or_create(name=data.pop("name"), defaults=data)
            hospital.specialties.set([specialties[s] for s in spec_names])
            hospitals.append(hospital)

        doctors = []
        target_rating = {}
        for name, spec, h_idx, qual, years, fee, rating, days, start, end in DOCTORS:
            doctor, _ = Doctor.objects.get_or_create(
                name=name,
                hospital=hospitals[h_idx],
                defaults={
                    "specialty": specialties[spec],
                    "qualification": qual,
                    "experience_years": years,
                    "consultation_fee": Decimal(fee),
                    "available_days": days,
                    "start_time": time(start, 0),
                    "end_time": time(end, 0),
                    "slot_minutes": 30,
                    "about": (
                        f"{name} is a {spec.lower()} specialist with {years} years of experience "
                        f"at {hospitals[h_idx].name}."
                    ),
                },
            )
            doctors.append(doctor)
            target_rating[doctor.id] = float(rating)

        categories = {}
        for name, icon in CATEGORIES:
            categories[name], _ = MedicineCategory.objects.get_or_create(name=name, defaults={"icon": icon})
        for name, cat, maker, comp, pack, price, mrp, stock, rx in MEDICINES:
            Medicine.objects.get_or_create(
                name=name,
                defaults={
                    "category": categories[cat], "manufacturer": maker, "composition": comp, "pack_size": pack,
                    "price": Decimal(price), "mrp": Decimal(mrp), "stock": stock, "requires_prescription": rx,
                    "description": f"{name} - {comp}. {pack}.",
                },
            )
        # a couple of low-stock items so the store dashboard has alerts
        Medicine.objects.filter(name__in=["Glucometer Test Strips", "Digital Thermometer"]).update(stock=6)

        # ---------------- logins
        def make_user(username, password, **fields):
            user = User.objects.filter(username=username).first()
            if user is None:
                user = User.objects.create_user(username=username, password=password, **fields)
            return user

        patients = []
        for username, pwd, first, last, phone, dob, address, health in PATIENTS:
            user = make_user(username, pwd, first_name=first, last_name=last, phone=phone, date_of_birth=dob,
                             address=address, email=f"{username}@medibook.local", role="patient")
            HealthProfile.objects.update_or_create(user=user, defaults=health)
            patients.append(user)

        for doctor in doctors:
            first = doctor.name.replace("Dr. ", "").split()[0].lower()
            if doctor.user_id is None:
                parts = doctor.name.replace("Dr. ", "").split()
                doctor.user = make_user(f"dr.{first}", "Doctor@123", first_name=parts[0], last_name=" ".join(parts[1:]),
                                        email=f"dr.{first}@medibook.local", role="doctor")
                doctor.save(update_fields=["user"])

        for hospital in hospitals:
            word = hospital.name.split()[0].lower().replace("'", "")
            make_user(f"{word}.admin", "Hospital@123", first_name=hospital.name.split()[0], last_name="Admin",
                      email=f"{word}.admin@medibook.local", role="hospital_admin", hospital=hospital)

        make_user(STORE_STAFF[0], STORE_STAFF[1], first_name=STORE_STAFF[2], last_name=STORE_STAFF[3],
                  email="pharmacy@medibook.local", role="pharmacist")

        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@medibook.local", "Admin@123", role="admin",
                                          first_name="Platform", last_name="Admin")

        # ---------------- demo activity (only once)
        if not Appointment.objects.exists():
            self._seed_activity(rnd, doctors, patients, target_rating)

        if options.get("verbosity", 1) > 0:
          self.stdout.write(self.style.SUCCESS(
            f"Seeded {Hospital.objects.count()} hospitals, {Doctor.objects.count()} doctors, "
            f"{Medicine.objects.count()} medicines, {User.objects.count()} users, "
            f"{Appointment.objects.count()} appointments, {Review.objects.count()} reviews, {Order.objects.count()} orders.\n\n"
            "Demo logins:\n"
            "  Patient         demo / Demo@12345   (also ravi, meena, sara / Patient@123)\n"
            "  Doctor          dr.vikram / Doctor@123   (any doctor: dr.<firstname>)\n"
            "  Hospital admin  carewell.admin / Hospital@123\n"
            "  Pharmacy store  pharmacy / Pharmacy@123\n"
            "  Platform admin  admin / Admin@123"
        ))

    def _pay(self, user, purpose, amount, method, status="success", **target):
        return Payment.objects.create(
            user=user, purpose=purpose, amount=amount, method=method, status=status, gateway="simulated",
            paid_at=timezone.now() if status == "success" else None, **target,
        )

    def _seed_activity(self, rnd, doctors, patients, target_rating):
        today = timezone.localdate()
        methods = ["upi", "card", "netbanking", "upi"]
        demo, ravi, meena, sara = patients

        # Past completed visits with reviews -> doctors get real ratings
        for doctor in doctors:
            slots = doctor.all_slots()
            for i in range(rnd.randint(3, 5)):
                day = next_working_day(doctor, today - timedelta(days=rnd.randint(3, 60)), step=-1)
                patient = rnd.choice(patients)
                slot = slots[(i * 3) % len(slots)]
                if Appointment.objects.filter(doctor=doctor, date=day, time=slot).exists():
                    continue
                diag, rx, notes = rnd.choice(DIAGNOSES)
                appt = Appointment.objects.create(
                    patient=patient, doctor=doctor, date=day, time=slot, status="completed", fee=doctor.consultation_fee,
                    reason=rnd.choice(["Fever and cough", "Follow-up visit", "Routine check-up", "Pain for a week", ""]),
                    diagnosis=diag, prescription=rx, doctor_notes=notes,
                    completed_at=timezone.make_aware(datetime.combine(day, slot)) + timedelta(minutes=25),
                )
                self._pay(patient, "appointment", appt.fee, rnd.choice(methods), appointment=appt)
                if patient == demo and doctor.name == "Dr. Vikram Reddy":
                    continue  # left un-reviewed on purpose: demo patient has feedback to give
                target = target_rating[doctor.id]
                rating = 5 if rnd.random() < (target - 4.0) else (4 if rnd.random() < 0.85 else 3)
                Review.objects.create(
                    appointment=appt, patient=patient, doctor=doctor, rating=rating,
                    explanation_rating=min(5, rating + rnd.choice([0, 0, 1])),
                    wait_time_rating=max(2, rating - rnd.choice([0, 1, 1])),
                    facility_rating=max(3, rating - rnd.choice([0, 0, 1])),
                    would_recommend=rating >= 4, comment=rnd.choice(COMMENTS[rating]),
                )

        # Guarantee: demo patient has one completed, un-reviewed visit with Dr. Vikram
        vikram = next(d for d in doctors if d.name == "Dr. Vikram Reddy")
        if not Appointment.objects.filter(patient=demo, doctor=vikram, status="completed", review__isnull=True).exists():
            day = next_working_day(vikram, today - timedelta(days=5), step=-1)
            appt = Appointment.objects.create(
                patient=demo, doctor=vikram, date=day, time=time(11, 0), status="completed", fee=vikram.consultation_fee,
                reason="Chest discomfort while climbing stairs", diagnosis="Stable angina – needs evaluation",
                prescription="Atorvastatin 10 mg – 1 tablet at night – 30 days\nAspirin 75 mg – once daily after lunch\nPantoprazole 40 mg – before breakfast – 14 days\nECG and lipid profile test", doctor_notes="Avoid strenuous exercise until tests are reviewed. Follow up in 1 week.",
                completed_at=timezone.now() - timedelta(days=5),
            )
            self._pay(demo, "appointment", appt.fee, "upi", appointment=appt)

        # Today's & upcoming confirmed appointments (doctor + hospital dashboards)
        for idx, doctor in enumerate(doctors):
            slots = doctor.all_slots()
            if doctor.works_on(today):
                for j, patient in enumerate(rnd.sample(patients, 2)):
                    slot = slots[min(len(slots) - 1, 2 + j * 4)]
                    if not Appointment.objects.filter(doctor=doctor, date=today, time=slot).exists():
                        a = Appointment.objects.create(patient=patient, doctor=doctor, date=today, time=slot, status="confirmed",
                                                       fee=doctor.consultation_fee, reason=rnd.choice(["Fever since 2 days", "Follow-up", "Headache", "Skin rash"]))
                        self._pay(patient, "appointment", a.fee, rnd.choice(methods), appointment=a)
            day = next_working_day(doctor, today + timedelta(days=1 + idx % 3))
            patient = patients[idx % len(patients)]
            slot = slots[(idx * 2) % len(slots)]
            if not Appointment.objects.filter(doctor=doctor, date=day, time=slot).exists():
                a = Appointment.objects.create(patient=patient, doctor=doctor, date=day, time=slot, status="confirmed",
                                               fee=doctor.consultation_fee, reason="Consultation")
                self._pay(patient, "appointment", a.fee, rnd.choice(methods), appointment=a)

        # Medicine orders in every state (pharmacy dashboard)
        def order(user, lines, status, method, pay_status):
            meds = {m.name: m for m in Medicine.objects.filter(name__in=[n for n, _ in lines])}
            subtotal = sum(meds[n].price * q for n, q in lines)
            delivery = Decimal("0") if subtotal >= 499 else Decimal("40")
            o = Order.objects.create(user=user, address=user.address, phone=user.phone, subtotal=subtotal,
                                     delivery_fee=delivery, total=subtotal + delivery, status=status)
            for n, q in lines:
                OrderItem.objects.create(order=o, medicine=meds[n], medicine_name=n, quantity=q, price=meds[n].price)
            self._pay(user, "order", o.total, method, status=pay_status, order=o)

        order(demo, [("Metformin 500 mg Tablet", 2), ("Glucometer Test Strips", 1)], "delivered", "upi", "success")
        order(demo, [("Vitamin D3 60000 IU Capsule", 1), ("Multivitamin Tablets", 1)], "shipped", "card", "success")
        order(ravi, [("Amlodipine 5 mg Tablet", 2), ("Atorvastatin 10 mg Tablet", 2)], "placed", "cod", "cod_pending")
        order(meena, [("Cetirizine 10 mg Tablet", 1), ("Steam Inhalation Capsules", 1), ("Paracetamol 650 mg Tablet", 1)], "placed", "upi", "success")
        order(sara, [("Moisturising Cream 100 g", 1), ("Calamine Lotion 100 ml", 1)], "delivered", "netbanking", "success")
