from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.db import models

WEEK_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


class Specialty(models.Model):
    name = models.CharField(max_length=100, unique=True)
    icon = models.CharField(max_length=8, default="🩺")
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "specialties"

    def __str__(self):
        return self.name


class Hospital(models.Model):
    name = models.CharField(max_length=200)
    city = models.CharField(max_length=100, db_index=True)
    address = models.TextField()
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    description = models.TextField(blank=True)
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=Decimal("4.0"))
    beds = models.PositiveIntegerField(default=100)
    emergency_available = models.BooleanField(default=True)
    established_year = models.PositiveIntegerField(null=True, blank=True)
    specialties = models.ManyToManyField(Specialty, related_name="hospitals", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-rating", "name"]

    def __str__(self):
        return f"{self.name} ({self.city})"


class Doctor(models.Model):
    # Login account for the doctor (role="doctor"); optional so doctors can be listed before they sign in
    user = models.OneToOneField(
        "accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="doctor_profile"
    )
    name = models.CharField(max_length=150)
    specialty = models.ForeignKey(Specialty, on_delete=models.PROTECT, related_name="doctors")
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name="doctors")
    qualification = models.CharField(max_length=200)
    experience_years = models.PositiveSmallIntegerField(default=1)
    consultation_fee = models.DecimalField(max_digits=8, decimal_places=2)
    # Average of patient reviews (kept up to date automatically when a review is saved)
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=Decimal("0.0"))
    review_count = models.PositiveIntegerField(default=0)
    about = models.TextField(blank=True)
    available_days = models.CharField(
        max_length=40,
        default="Mon,Tue,Wed,Thu,Fri",
        help_text="Comma separated, e.g. Mon,Tue,Wed,Thu,Fri,Sat",
    )
    start_time = models.TimeField(default=time(9, 0))
    end_time = models.TimeField(default=time(17, 0))
    slot_minutes = models.PositiveSmallIntegerField(default=30)

    class Meta:
        ordering = ["-rating", "name"]

    def __str__(self):
        return f"{self.name} - {self.specialty}"

    def working_days(self):
        return [d.strip() for d in self.available_days.split(",") if d.strip()]

    def works_on(self, day: date) -> bool:
        return WEEK_DAYS[day.weekday()] in self.working_days()

    def next_available_date(self, days_ahead=14):
        """First day (from today) with at least one free, future slot; None if fully booked."""
        from django.utils import timezone

        from appointments.models import Appointment  # avoid circular import

        today = timezone.localdate()
        now_time = timezone.localtime().time()
        slots = self.all_slots()
        if not slots:
            return None
        booked = {}
        for d, t in Appointment.objects.filter(
            doctor=self, date__gte=today, date__lte=today + timedelta(days=days_ahead), status__in=Appointment.ACTIVE_STATUSES
        ).values_list("date", "time"):
            booked.setdefault(d, set()).add(t)
        for offset in range(days_ahead + 1):
            day = today + timedelta(days=offset)
            if not self.works_on(day):
                continue
            taken = booked.get(day, set())
            if any(s not in taken and not (offset == 0 and s <= now_time) for s in slots):
                return day
        return None

    def all_slots(self):
        """Every time slot in a working day, e.g. [09:00, 09:30, ...]."""
        slots = []
        current = datetime.combine(date.today(), self.start_time)
        end = datetime.combine(date.today(), self.end_time)
        step = timedelta(minutes=self.slot_minutes or 30)
        while current + step <= end:
            slots.append(current.time())
            current += step
        return slots
