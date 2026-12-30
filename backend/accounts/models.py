from datetime import date

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_CHOICES = [
        ("patient", "Patient"),
        ("doctor", "Doctor"),
        ("hospital_admin", "Hospital admin"),
        ("pharmacist", "Pharmacy store"),
        ("admin", "Platform admin"),
    ]

    phone = models.CharField(max_length=15, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="patient", db_index=True)
    address = models.TextField(blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    # Only used for hospital admin accounts: which hospital they manage
    hospital = models.ForeignKey(
        "hospitals.Hospital", null=True, blank=True, on_delete=models.SET_NULL, related_name="staff"
    )

    def __str__(self):
        return self.get_full_name() or self.username

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        today = date.today()
        dob = self.date_of_birth
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


# Pre-existing conditions stored as yes/no columns (easy to filter & report on)
CONDITION_FIELDS = [
    ("diabetes", "Diabetes (Sugar)"),
    ("hypertension", "Hypertension (BP)"),
    ("thyroid", "Thyroid disorder"),
    ("asthma", "Asthma / COPD"),
    ("heart_disease", "Heart disease"),
    ("kidney_disease", "Kidney disease"),
    ("high_cholesterol", "High cholesterol"),
    ("arthritis", "Arthritis"),
]


class HealthProfile(models.Model):
    """Medical background a patient fills in once; shown to their doctors at consultation."""

    GENDER_CHOICES = [("male", "Male"), ("female", "Female"), ("other", "Other")]
    BLOOD_GROUPS = [(g, g) for g in ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]]
    SMOKING_CHOICES = [("never", "Never"), ("former", "Former smoker"), ("current", "Current smoker")]
    ALCOHOL_CHOICES = [("never", "Never"), ("occasional", "Occasionally"), ("regular", "Regularly")]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="health_profile")

    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True)
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUPS, blank=True)
    height_cm = models.PositiveSmallIntegerField(null=True, blank=True)
    weight_kg = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)

    # Pre-existing conditions
    diabetes = models.BooleanField("Diabetes (Sugar)", default=False)
    hypertension = models.BooleanField("Hypertension (BP)", default=False)
    thyroid = models.BooleanField("Thyroid disorder", default=False)
    asthma = models.BooleanField("Asthma / COPD", default=False)
    heart_disease = models.BooleanField("Heart disease", default=False)
    kidney_disease = models.BooleanField("Kidney disease", default=False)
    high_cholesterol = models.BooleanField("High cholesterol", default=False)
    arthritis = models.BooleanField("Arthritis", default=False)
    other_conditions = models.CharField(max_length=255, blank=True)

    allergies = models.CharField(max_length=255, blank=True, help_text="e.g. Penicillin, peanuts")
    current_medications = models.TextField(blank=True)
    past_surgeries = models.TextField(blank=True)
    smoking = models.CharField(max_length=10, choices=SMOKING_CHOICES, default="never")
    alcohol = models.CharField(max_length=12, choices=ALCOHOL_CHOICES, default="never")

    emergency_contact_name = models.CharField(max_length=100, blank=True)
    emergency_contact_relation = models.CharField(max_length=50, blank=True)
    emergency_contact_phone = models.CharField(max_length=15, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Health profile of {self.user}"

    def condition_labels(self):
        labels = [label for field, label in CONDITION_FIELDS if getattr(self, field)]
        if self.other_conditions:
            labels.append(self.other_conditions)
        return labels

    @property
    def bmi(self):
        if self.height_cm and self.weight_kg:
            metres = self.height_cm / 100
            return round(float(self.weight_kg) / (metres * metres), 1)
        return None

    def completeness(self):
        """Percent of key fields filled in (drives the progress bar on the patient dashboard)."""
        checks = [
            bool(self.gender),
            bool(self.blood_group),
            bool(self.height_cm),
            bool(self.weight_kg),
            bool(self.user.date_of_birth),
            bool(self.user.phone),
            bool(self.emergency_contact_name and self.emergency_contact_phone),
            self.updated_at is not None and self.pk is not None,
        ]
        return int(round(sum(checks) / len(checks) * 100))
