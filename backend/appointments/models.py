from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg, Count

from hospitals.models import Doctor


class Appointment(models.Model):
    STATUS_CHOICES = [
        ("pending_payment", "Pending payment"),
        ("confirmed", "Confirmed"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
        ("no_show", "No-show"),
    ]
    # Appointments in these states block the time slot for other patients
    ACTIVE_STATUSES = ["pending_payment", "confirmed"]

    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="appointments")
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name="appointments")
    date = models.DateField(db_index=True)
    time = models.TimeField()
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending_payment", db_index=True)
    fee = models.DecimalField(max_digits=8, decimal_places=2)

    # Filled in by the doctor when the consultation is completed
    diagnosis = models.TextField(blank=True)
    prescription = models.TextField(blank=True)
    doctor_notes = models.TextField(blank=True, help_text="Advice / follow-up instructions shown to the patient")
    completed_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-time"]

    def __str__(self):
        return f"{self.patient} with {self.doctor.name} on {self.date} {self.time:%H:%M}"


def rating_field(label):
    return models.PositiveSmallIntegerField(label, validators=[MinValueValidator(1), MaxValueValidator(5)])


class Review(models.Model):
    """Feedback a patient leaves after a completed consultation. Drives the doctor's rating."""

    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE, related_name="review")
    patient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name="reviews")

    rating = rating_field("Overall experience")
    explanation_rating = rating_field("Doctor explained clearly")
    wait_time_rating = rating_field("Waiting time")
    facility_rating = rating_field("Clinic staff & facility")
    would_recommend = models.BooleanField(default=True)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.rating}★ for {self.doctor.name} by {self.patient}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        refresh_doctor_rating(self.doctor)

    def delete(self, *args, **kwargs):
        doctor = self.doctor
        super().delete(*args, **kwargs)
        refresh_doctor_rating(doctor)


def refresh_doctor_rating(doctor):
    """Doctor rating = average of all overall ratings, to one decimal place."""
    stats = Review.objects.filter(doctor=doctor).aggregate(avg=Avg("rating"), count=Count("id"))
    doctor.review_count = stats["count"] or 0
    doctor.rating = Decimal(str(round(stats["avg"], 1))) if stats["avg"] is not None else Decimal("0.0")
    doctor.save(update_fields=["rating", "review_count"])
