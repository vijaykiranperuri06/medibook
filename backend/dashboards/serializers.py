from rest_framework import serializers

from accounts.models import HealthProfile
from accounts.serializers import HealthProfileSerializer
from appointments.models import Appointment, Review
from appointments.serializers import ReviewSerializer
from hospitals.models import Doctor
from pharmacy.models import Medicine, Order
from pharmacy.serializers import OrderItemSerializer


def health_profile_of(user):
    try:
        return user.health_profile
    except HealthProfile.DoesNotExist:
        return None


def patient_summary(user):
    """Compact patient card used in doctor / hospital lists."""
    hp = health_profile_of(user)
    return {
        "id": user.id,
        "name": user.get_full_name() or user.username,
        "age": user.age,
        "gender": hp.get_gender_display() if hp and hp.gender else "",
        "phone": user.phone,
        "blood_group": hp.blood_group if hp else "",
        "conditions": hp.condition_labels() if hp else [],
        "allergies": hp.allergies if hp else "",
    }


def latest_payment_status(obj):
    payment = obj.payments.order_by("-created_at").first()
    return payment.status if payment else None


class StaffAppointmentSerializer(serializers.ModelSerializer):
    """Appointment as seen by a doctor or hospital admin."""

    time = serializers.TimeField(format="%H:%M")
    patient = serializers.SerializerMethodField()
    doctor_name = serializers.CharField(source="doctor.name", read_only=True)
    specialty_name = serializers.CharField(source="doctor.specialty.name", read_only=True)
    payment_status = serializers.SerializerMethodField()
    review = serializers.SerializerMethodField()

    class Meta:
        model = Appointment
        fields = [
            "id",
            "date",
            "time",
            "status",
            "reason",
            "fee",
            "doctor",
            "doctor_name",
            "specialty_name",
            "patient",
            "payment_status",
            "diagnosis",
            "prescription",
            "doctor_notes",
            "completed_at",
            "review",
        ]

    def get_patient(self, obj):
        return patient_summary(obj.patient)

    def get_payment_status(self, obj):
        return latest_payment_status(obj)

    def get_review(self, obj):
        try:
            return ReviewSerializer(obj.review).data
        except Review.DoesNotExist:
            return None


class ConsultationDetailSerializer(StaffAppointmentSerializer):
    """Full view a doctor needs during a consultation."""

    health_profile = serializers.SerializerMethodField()
    previous_visits = serializers.SerializerMethodField()

    class Meta(StaffAppointmentSerializer.Meta):
        fields = StaffAppointmentSerializer.Meta.fields + ["health_profile", "previous_visits"]

    def get_health_profile(self, obj):
        hp = health_profile_of(obj.patient)
        return HealthProfileSerializer(hp).data if hp else None

    def get_previous_visits(self, obj):
        visits = (
            Appointment.objects.filter(patient=obj.patient, status="completed")
            .exclude(pk=obj.pk)
            .select_related("doctor")
            .order_by("-date")[:5]
        )
        return [
            {
                "id": v.id,
                "date": v.date,
                "doctor_name": v.doctor.name,
                "diagnosis": v.diagnosis,
                "prescription": v.prescription,
            }
            for v in visits
        ]


class CompleteConsultationSerializer(serializers.Serializer):
    diagnosis = serializers.CharField(max_length=2000)
    prescription = serializers.CharField(max_length=4000, required=False, allow_blank=True)
    doctor_notes = serializers.CharField(max_length=2000, required=False, allow_blank=True)


class DoctorSettingsSerializer(serializers.ModelSerializer):
    start_time = serializers.TimeField(format="%H:%M", input_formats=["%H:%M", "%H:%M:%S"])
    end_time = serializers.TimeField(format="%H:%M", input_formats=["%H:%M", "%H:%M:%S"])

    class Meta:
        model = Doctor
        fields = ["consultation_fee", "about", "qualification", "available_days", "start_time", "end_time", "slot_minutes"]

    def validate_available_days(self, value):
        valid = {"Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"}
        days = [d.strip() for d in value.split(",") if d.strip()]
        if not days or any(d not in valid for d in days):
            raise serializers.ValidationError("Choose at least one day.")
        return ",".join(days)

    def validate(self, attrs):
        start = attrs.get("start_time", getattr(self.instance, "start_time", None))
        end = attrs.get("end_time", getattr(self.instance, "end_time", None))
        if start and end and start >= end:
            raise serializers.ValidationError("End time must be after start time.")
        slot = attrs.get("slot_minutes", getattr(self.instance, "slot_minutes", 30))
        if slot not in (10, 15, 20, 30, 45, 60):
            raise serializers.ValidationError("Slot length must be 10, 15, 20, 30, 45 or 60 minutes.")
        return attrs


class StoreOrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    customer = serializers.SerializerMethodField()
    payment_status = serializers.SerializerMethodField()
    payment_method = serializers.SerializerMethodField()
    needs_prescription = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "id",
            "customer",
            "address",
            "phone",
            "subtotal",
            "delivery_fee",
            "total",
            "status",
            "items",
            "payment_status",
            "payment_method",
            "needs_prescription",
            "created_at",
            "updated_at",
        ]

    def get_customer(self, obj):
        return {"id": obj.user_id, "name": obj.user.get_full_name() or obj.user.username, "phone": obj.user.phone}

    def _payment(self, obj):
        return obj.payments.order_by("-created_at").first()

    def get_payment_status(self, obj):
        payment = self._payment(obj)
        return payment.status if payment else None

    def get_payment_method(self, obj):
        payment = self._payment(obj)
        return payment.method if payment else None

    def get_needs_prescription(self, obj):
        return any(item.medicine.requires_prescription for item in obj.items.all())


class InventorySerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_icon = serializers.CharField(source="category.icon", read_only=True)

    class Meta:
        model = Medicine
        fields = [
            "id",
            "name",
            "category_name",
            "category_icon",
            "manufacturer",
            "pack_size",
            "price",
            "mrp",
            "stock",
            "requires_prescription",
        ]
        read_only_fields = ["id", "name", "category_name", "category_icon", "manufacturer", "pack_size", "requires_prescription"]

    def validate(self, attrs):
        price = attrs.get("price", getattr(self.instance, "price", None))
        mrp = attrs.get("mrp", getattr(self.instance, "mrp", None))
        if price is not None and price <= 0:
            raise serializers.ValidationError("Price must be greater than zero.")
        if price is not None and mrp is not None and price > mrp:
            raise serializers.ValidationError("Selling price can't be higher than MRP.")
        return attrs
