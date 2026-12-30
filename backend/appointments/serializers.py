from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

from .models import Appointment, Review

MAX_DAYS_AHEAD = 60


class ReviewSerializer(serializers.ModelSerializer):
    rating = serializers.IntegerField(min_value=1, max_value=5)
    explanation_rating = serializers.IntegerField(min_value=1, max_value=5)
    wait_time_rating = serializers.IntegerField(min_value=1, max_value=5)
    facility_rating = serializers.IntegerField(min_value=1, max_value=5)
    patient_name = serializers.SerializerMethodField()
    comment = serializers.CharField(required=False, allow_blank=True, max_length=1000)

    class Meta:
        model = Review
        fields = [
            "id",
            "rating",
            "explanation_rating",
            "wait_time_rating",
            "facility_rating",
            "would_recommend",
            "comment",
            "patient_name",
            "created_at",
        ]
        read_only_fields = ["id", "patient_name", "created_at"]

    def get_patient_name(self, obj):
        # Privacy: show first name + last initial only
        first = obj.patient.first_name or obj.patient.username
        last = obj.patient.last_name[:1]
        return f"{first} {last}." if last else first


class AppointmentSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source="doctor.name", read_only=True)
    specialty_name = serializers.CharField(source="doctor.specialty.name", read_only=True)
    hospital_name = serializers.CharField(source="doctor.hospital.name", read_only=True)
    hospital_city = serializers.CharField(source="doctor.hospital.city", read_only=True)
    hospital_address = serializers.CharField(source="doctor.hospital.address", read_only=True)
    time = serializers.TimeField(format="%H:%M", input_formats=["%H:%M", "%H:%M:%S"])
    review = serializers.SerializerMethodField()
    can_review = serializers.SerializerMethodField()

    class Meta:
        model = Appointment
        fields = [
            "id",
            "doctor",
            "doctor_name",
            "specialty_name",
            "hospital_name",
            "hospital_city",
            "hospital_address",
            "date",
            "time",
            "reason",
            "status",
            "fee",
            "diagnosis",
            "prescription",
            "doctor_notes",
            "completed_at",
            "review",
            "can_review",
            "created_at",
        ]
        read_only_fields = [
            "status",
            "fee",
            "diagnosis",
            "prescription",
            "doctor_notes",
            "completed_at",
            "created_at",
        ]

    def _review(self, obj):
        try:
            return obj.review
        except Review.DoesNotExist:
            return None

    def get_review(self, obj):
        review = self._review(obj)
        return ReviewSerializer(review).data if review else None

    def get_can_review(self, obj):
        return obj.status == "completed" and self._review(obj) is None

    def validate(self, attrs):
        doctor = attrs["doctor"]
        day = attrs["date"]
        slot = attrs["time"]
        today = timezone.localdate()

        if day < today:
            raise serializers.ValidationError("You can't book an appointment in the past.")
        if day > today + timedelta(days=MAX_DAYS_AHEAD):
            raise serializers.ValidationError(f"Appointments can be booked up to {MAX_DAYS_AHEAD} days ahead.")
        if not doctor.works_on(day):
            raise serializers.ValidationError(f"{doctor.name} is not available on this day.")
        if slot not in doctor.all_slots():
            raise serializers.ValidationError("Please choose one of the listed time slots.")
        if day == today and slot <= timezone.localtime().time():
            raise serializers.ValidationError("This time has already passed. Please pick a later slot.")
        if Appointment.objects.filter(
            doctor=doctor, date=day, time=slot, status__in=Appointment.ACTIVE_STATUSES
        ).exists():
            raise serializers.ValidationError("Sorry, this slot was just booked. Please pick another time.")

        request = self.context.get("request")
        if request and Appointment.objects.filter(
            patient=request.user, date=day, time=slot, status__in=Appointment.ACTIVE_STATUSES
        ).exists():
            raise serializers.ValidationError("You already have another appointment at this time.")
        return attrs
