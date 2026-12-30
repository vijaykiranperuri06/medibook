"""
Role dashboards. Every view checks the user's role, and every query is scoped to
that user's own data (a doctor sees only their patients, a hospital admin only their hospital).
"""
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Avg, Count, Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import CONDITION_FIELDS, HealthProfile
from accounts.permissions import IsDoctor, IsHospitalAdmin, IsPatient, IsPharmacist, IsPlatformAdmin
from appointments.models import Appointment, Review
from appointments.serializers import AppointmentSerializer, ReviewSerializer
from hospitals.models import Doctor, Hospital
from payments.models import Payment
from payments.serializers import PaymentSerializer
from payments.services import mark_paid
from pharmacy.models import Medicine, Order
from pharmacy.serializers import OrderSerializer

from .serializers import (
    CompleteConsultationSerializer,
    ConsultationDetailSerializer,
    DoctorSettingsSerializer,
    InventorySerializer,
    StaffAppointmentSerializer,
    StoreOrderSerializer,
)

User = get_user_model()
LOW_STOCK = 10
BOOKED = ["confirmed", "completed"]  # appointments that count as revenue


def money(value):
    return f"{(value or Decimal('0')):.2f}"


def appointment_qs():
    return Appointment.objects.select_related(
        "patient", "patient__health_profile", "doctor", "doctor__specialty", "doctor__hospital"
    ).prefetch_related("payments")


# =====================================================================  PATIENT
class PatientDashboardView(APIView):
    """GET /api/patient/dashboard/"""

    permission_classes = [IsPatient]

    def get(self, request):
        user = request.user
        today = timezone.localdate()
        profile, _ = HealthProfile.objects.get_or_create(user=user)
        appts = Appointment.objects.filter(patient=user).select_related("doctor__specialty", "doctor__hospital")
        upcoming = appts.filter(status__in=Appointment.ACTIVE_STATUSES, date__gte=today).order_by("date", "time")
        to_review = appts.filter(status="completed", review__isnull=True).order_by("-date")
        orders = Order.objects.filter(user=user).prefetch_related("items")
        ctx = {"request": request}

        return Response(
            {
                "stats": {
                    "upcoming": upcoming.count(),
                    "completed_visits": appts.filter(status="completed").count(),
                    "active_orders": orders.filter(status__in=["pending_payment", "placed", "shipped"]).count(),
                    "pending_feedback": to_review.count(),
                    "total_spent": money(
                        Payment.objects.filter(user=user, status="success").aggregate(s=Sum("amount"))["s"]
                    ),
                },
                "next_appointment": AppointmentSerializer(upcoming.first(), context=ctx).data if upcoming.exists() else None,
                "pending_feedback": AppointmentSerializer(to_review[:3], many=True, context=ctx).data,
                "recent_prescriptions": AppointmentSerializer(
                    appts.filter(status="completed").exclude(prescription="").order_by("-date")[:3], many=True, context=ctx
                ).data,
                "recent_orders": OrderSerializer(orders[:3], many=True).data,
                "health": {
                    "completeness": profile.completeness(),
                    "conditions": profile.condition_labels(),
                    "blood_group": profile.blood_group,
                    "bmi": profile.bmi,
                    "allergies": profile.allergies,
                },
            }
        )


# =====================================================================  DOCTOR
def current_doctor(request):
    doctor = getattr(request.user, "doctor_profile", None)
    if doctor is None:
        raise NotFound("This login isn't linked to a doctor profile yet. Ask the admin to link it.")
    return doctor


class DoctorDashboardView(APIView):
    """GET /api/doctor/dashboard/"""

    permission_classes = [IsDoctor]

    def get(self, request):
        doctor = current_doctor(request)
        today = timezone.localdate()
        month_start = today.replace(day=1)
        appts = Appointment.objects.filter(doctor=doctor)
        reviews = Review.objects.filter(doctor=doctor).select_related("patient")
        review_stats = reviews.aggregate(n=Count("id"), rec=Count("id", filter=Q(would_recommend=True)))
        breakdown = {str(s): 0 for s in range(5, 0, -1)}
        for row in reviews.values("rating").annotate(n=Count("id")):
            breakdown[str(row["rating"])] = row["n"]

        today_list = appointment_qs().filter(doctor=doctor, date=today, status__in=["confirmed", "completed", "no_show"]).order_by("time")
        return Response(
            {
                "doctor": {
                    "id": doctor.id,
                    "name": doctor.name,
                    "specialty": doctor.specialty.name,
                    "hospital": doctor.hospital.name,
                    "hospital_city": doctor.hospital.city,
                    "rating": doctor.rating,
                    "review_count": doctor.review_count,
                },
                "stats": {
                    "today": today_list.exclude(status="no_show").count(),
                    "upcoming": appts.filter(status="confirmed", date__gte=today).count(),
                    "completed": appts.filter(status="completed").count(),
                    "patients": appts.filter(status__in=BOOKED).values("patient").distinct().count(),
                    "earnings_month": money(
                        appts.filter(status__in=BOOKED, date__gte=month_start, date__lte=today).aggregate(s=Sum("fee"))["s"]
                    ),
                    "recommend_percent": round(review_stats["rec"] * 100 / review_stats["n"]) if review_stats["n"] else None,
                },
                "today": StaffAppointmentSerializer(today_list, many=True).data,
                "rating_breakdown": breakdown,
                "recent_reviews": ReviewSerializer(reviews[:5], many=True).data,
            }
        )


class DoctorAppointmentsView(APIView):
    """GET /api/doctor/appointments/?scope=today|upcoming|past"""

    permission_classes = [IsDoctor]

    def get(self, request):
        doctor = current_doctor(request)
        today = timezone.localdate()
        scope = request.query_params.get("scope", "upcoming")
        qs = appointment_qs().filter(doctor=doctor).exclude(status="pending_payment")
        if scope == "today":
            qs = qs.filter(date=today).order_by("time")
        elif scope == "past":
            qs = qs.filter(Q(date__lt=today) | Q(status__in=["completed", "cancelled", "no_show"])).order_by("-date", "-time")
        else:
            qs = qs.filter(date__gte=today, status="confirmed").order_by("date", "time")
        return Response(StaffAppointmentSerializer(qs[:100], many=True).data)


class DoctorConsultationView(APIView):
    """
    GET  /api/doctor/appointments/<id>/            -> patient details + health profile
    POST /api/doctor/appointments/<id>/complete/   -> {diagnosis, prescription, doctor_notes}
    POST /api/doctor/appointments/<id>/no-show/
    """

    permission_classes = [IsDoctor]

    def get_appointment(self, request, pk):
        return get_object_or_404(appointment_qs(), pk=pk, doctor=current_doctor(request))

    def get(self, request, pk, action=None):
        return Response(ConsultationDetailSerializer(self.get_appointment(request, pk)).data)

    def post(self, request, pk, action):
        appt = self.get_appointment(request, pk)
        if appt.status != "confirmed":
            raise ValidationError({"detail": "Only confirmed (paid) appointments can be updated."})
        if appt.date > timezone.localdate() and not settings.ALLOW_EARLY_COMPLETION:
            raise ValidationError({"detail": "You can update this appointment on or after its date."})

        if action == "complete":
            data = CompleteConsultationSerializer(data=request.data)
            data.is_valid(raise_exception=True)
            appt.diagnosis = data.validated_data["diagnosis"]
            appt.prescription = data.validated_data.get("prescription", "")
            appt.doctor_notes = data.validated_data.get("doctor_notes", "")
            appt.status = "completed"
            appt.completed_at = timezone.now()
            appt.save()
        elif action == "no-show":
            appt.status = "no_show"
            appt.save(update_fields=["status", "updated_at"])
        else:
            raise NotFound()
        return Response(ConsultationDetailSerializer(appt).data)


class DoctorSettingsView(APIView):
    """GET / PATCH /api/doctor/settings/ -> fee, timings, working days, about"""

    permission_classes = [IsDoctor]

    def get(self, request):
        return Response(DoctorSettingsSerializer(current_doctor(request)).data)

    def patch(self, request):
        serializer = DoctorSettingsSerializer(current_doctor(request), data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


# =====================================================================  HOSPITAL ADMIN
def current_hospital(request):
    if request.user.hospital_id is None:
        raise NotFound("This login isn't linked to a hospital yet. Ask the platform admin to link it.")
    return request.user.hospital


class HospitalDashboardView(APIView):
    """GET /api/hospital-admin/dashboard/"""

    permission_classes = [IsHospitalAdmin]

    def get(self, request):
        hospital = current_hospital(request)
        today = timezone.localdate()
        month_start = today.replace(day=1)
        appts = Appointment.objects.filter(doctor__hospital=hospital)

        doctors = (
            hospital.doctors.select_related("specialty")
            .annotate(
                booked=Count("appointments", filter=Q(appointments__status__in=BOOKED)),
                completed=Count("appointments", filter=Q(appointments__status="completed")),
                upcoming=Count("appointments", filter=Q(appointments__status="confirmed", appointments__date__gte=today)),
                revenue=Sum("appointments__fee", filter=Q(appointments__status__in=BOOKED)),
            )
            .order_by("-rating", "name")
        )
        specialties = (
            appts.filter(status__in=BOOKED)
            .values("doctor__specialty__name")
            .annotate(n=Count("id"))
            .order_by("-n")
        )
        recent = appointment_qs().filter(doctor__hospital=hospital).exclude(status="pending_payment").order_by("-date", "-time")[:15]
        rating = Doctor.objects.filter(hospital=hospital, review_count__gt=0).aggregate(a=Avg("rating"))["a"]

        return Response(
            {
                "hospital": {
                    "id": hospital.id,
                    "name": hospital.name,
                    "city": hospital.city,
                    "address": hospital.address,
                    "phone": hospital.phone,
                    "email": hospital.email,
                    "beds": hospital.beds,
                    "emergency_available": hospital.emergency_available,
                    "description": hospital.description,
                    "followers": hospital.followers.count(),
                },
                "stats": {
                    "doctors": doctors.count(),
                    "today": appts.filter(date=today, status__in=BOOKED).count(),
                    "upcoming": appts.filter(date__gte=today, status="confirmed").count(),
                    "completed_month": appts.filter(status="completed", date__gte=month_start).count(),
                    "revenue_month": money(
                        appts.filter(status__in=BOOKED, date__gte=month_start, date__lte=today).aggregate(s=Sum("fee"))["s"]
                    ),
                    "revenue_total": money(appts.filter(status__in=BOOKED).aggregate(s=Sum("fee"))["s"]),
                    "avg_doctor_rating": round(rating, 1) if rating else None,
                    "reviews": Review.objects.filter(doctor__hospital=hospital).count(),
                },
                "doctors": [
                    {
                        "id": d.id,
                        "name": d.name,
                        "specialty": d.specialty.name,
                        "fee": d.consultation_fee,
                        "rating": d.rating,
                        "review_count": d.review_count,
                        "booked": d.booked,
                        "completed": d.completed,
                        "upcoming": d.upcoming,
                        "revenue": money(d.revenue),
                        "available_days": d.available_days,
                        "has_login": d.user_id is not None,
                    }
                    for d in doctors
                ],
                "specialty_mix": [{"name": s["doctor__specialty__name"], "count": s["n"]} for s in specialties],
                "recent_appointments": StaffAppointmentSerializer(recent, many=True).data,
            }
        )


class HospitalSettingsView(APIView):
    """PATCH /api/hospital-admin/settings/ -> contact details, beds, emergency"""

    permission_classes = [IsHospitalAdmin]
    EDITABLE = {"phone", "email", "beds", "emergency_available", "description"}

    def patch(self, request):
        hospital = current_hospital(request)
        changed = []
        for field in self.EDITABLE & set(request.data.keys()):
            value = request.data[field]
            if field == "beds":
                try:
                    value = int(value)
                except (TypeError, ValueError):
                    raise ValidationError({"beds": ["Enter a whole number."]})
                if not 0 <= value <= 10000:
                    raise ValidationError({"beds": ["Enter a number between 0 and 10000."]})
            if field == "emergency_available":
                value = value in (True, "true", "1", 1)
            setattr(hospital, field, value)
            changed.append(field)
        if changed:
            hospital.save(update_fields=changed)
        return Response({"detail": "Saved", "updated": changed})


# =====================================================================  PHARMACY STORE
class StoreDashboardView(APIView):
    """GET /api/store/dashboard/"""

    permission_classes = [IsPharmacist]

    def get(self, request):
        today = timezone.localdate()
        orders = Order.objects.all()
        live = orders.filter(status__in=["placed", "shipped", "delivered"])
        return Response(
            {
                "stats": {
                    "to_pack": orders.filter(status="placed").count(),
                    "in_transit": orders.filter(status="shipped").count(),
                    "delivered": orders.filter(status="delivered").count(),
                    "orders_today": orders.filter(created_at__date=today).exclude(status="pending_payment").count(),
                    "revenue": money(live.aggregate(s=Sum("total"))["s"]),
                    "low_stock": Medicine.objects.filter(stock__lte=LOW_STOCK).count(),
                    "cod_to_collect": money(
                        orders.filter(status__in=["placed", "shipped"], payments__status="cod_pending").aggregate(s=Sum("total"))["s"]
                    ),
                },
                "low_stock_items": InventorySerializer(
                    Medicine.objects.filter(stock__lte=LOW_STOCK).select_related("category").order_by("stock")[:8], many=True
                ).data,
            }
        )


class StoreOrdersView(APIView):
    """GET /api/store/orders/?status=placed|shipped|delivered|cancelled|all"""

    permission_classes = [IsPharmacist]

    def get(self, request):
        status_filter = request.query_params.get("status", "placed")
        qs = (
            Order.objects.exclude(status="pending_payment")
            .select_related("user")
            .prefetch_related("items__medicine", "payments")
            .order_by("-created_at")
        )
        if status_filter != "all":
            qs = qs.filter(status=status_filter)
        return Response(StoreOrderSerializer(qs[:100], many=True).data)


class StoreOrderStatusView(APIView):
    """POST /api/store/orders/<id>/status/ {status: shipped|delivered}"""

    permission_classes = [IsPharmacist]
    NEXT = {"placed": "shipped", "shipped": "delivered"}

    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        new_status = request.data.get("status")
        if self.NEXT.get(order.status) != new_status:
            raise ValidationError({"detail": f"An order that is '{order.status}' can't be moved to '{new_status}'."})
        with transaction.atomic():
            order.status = new_status
            order.save(update_fields=["status", "updated_at"])
            if new_status == "delivered":
                # Cash collected by the delivery partner -> mark the COD payment as paid
                for payment in order.payments.filter(status="cod_pending"):
                    mark_paid(payment, method="cod")
        order = Order.objects.prefetch_related("items__medicine", "payments").select_related("user").get(pk=pk)
        return Response(StoreOrderSerializer(order).data)


class StoreInventoryView(APIView):
    """
    GET   /api/store/inventory/?search=&low=1
    PATCH /api/store/inventory/<id>/  {stock, price, mrp}
    """

    permission_classes = [IsPharmacist]

    def get(self, request, pk=None):
        qs = Medicine.objects.select_related("category").order_by("name")
        search = request.query_params.get("search", "").strip()
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(manufacturer__icontains=search))
        if request.query_params.get("low") == "1":
            qs = qs.filter(stock__lte=LOW_STOCK)
        return Response(InventorySerializer(qs, many=True).data)

    def patch(self, request, pk=None):
        medicine = get_object_or_404(Medicine, pk=pk)
        serializer = InventorySerializer(medicine, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


# =====================================================================  PLATFORM ADMIN
class PlatformDashboardView(APIView):
    """GET /api/platform/dashboard/"""

    permission_classes = [IsPlatformAdmin]

    def get(self, request):
        today = timezone.localdate()
        paid = Payment.objects.filter(status="success")
        roles = dict(User.objects.values_list("role").annotate(n=Count("id")))
        last_7 = []
        for offset in range(6, -1, -1):
            day = today - timedelta(days=offset)
            last_7.append(
                {
                    "date": day,
                    "bookings": Appointment.objects.filter(created_at__date=day).exclude(status="pending_payment").count(),
                    "orders": Order.objects.filter(created_at__date=day).exclude(status="pending_payment").count(),
                }
            )
        conditions = {
            label: HealthProfile.objects.filter(**{field: True}).count() for field, label in CONDITION_FIELDS
        }
        top_doctors = Doctor.objects.filter(review_count__gt=0).select_related("specialty", "hospital").order_by("-rating", "-review_count")[:5]

        return Response(
            {
                "stats": {
                    "patients": roles.get("patient", 0),
                    "doctors": Doctor.objects.count(),
                    "hospitals": Hospital.objects.count(),
                    "appointments": Appointment.objects.exclude(status="pending_payment").count(),
                    "orders": Order.objects.exclude(status="pending_payment").count(),
                    "revenue": money(paid.aggregate(s=Sum("amount"))["s"]),
                    "revenue_appointments": money(paid.filter(purpose="appointment").aggregate(s=Sum("amount"))["s"]),
                    "revenue_orders": money(paid.filter(purpose="order").aggregate(s=Sum("amount"))["s"]),
                    "refunds": money(Payment.objects.filter(status="refunded").aggregate(s=Sum("amount"))["s"]),
                    "reviews": Review.objects.count(),
                },
                "users_by_role": [{"role": r, "label": dict(User.ROLE_CHOICES)[r], "count": roles.get(r, 0)} for r, _ in User.ROLE_CHOICES],
                "payments_by_method": list(
                    paid.values("method").annotate(count=Count("id"), amount=Sum("amount")).order_by("-amount")
                ),
                "appointments_by_status": list(Appointment.objects.values("status").annotate(count=Count("id")).order_by("-count")),
                "activity_7d": last_7,
                "condition_prevalence": [{"label": k, "count": v} for k, v in conditions.items()],
                "top_doctors": [
                    {"id": d.id, "name": d.name, "specialty": d.specialty.name, "hospital": d.hospital.name, "rating": d.rating, "review_count": d.review_count}
                    for d in top_doctors
                ],
                "recent_payments": PaymentSerializer(
                    Payment.objects.select_related("user", "appointment__doctor", "order").order_by("-created_at")[:10], many=True
                ).data,
                "gateway": "razorpay" if settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET else "simulated",
            }
        )


class PlatformUsersView(APIView):
    """GET /api/platform/users/?role=&search="""

    permission_classes = [IsPlatformAdmin]

    def get(self, request):
        qs = User.objects.select_related("hospital").order_by("role", "username")
        role = request.query_params.get("role")
        if role:
            qs = qs.filter(role=role)
        search = request.query_params.get("search", "").strip()
        if search:
            qs = qs.filter(Q(username__icontains=search) | Q(first_name__icontains=search) | Q(last_name__icontains=search) | Q(email__icontains=search))
        return Response(
            [
                {
                    "id": u.id,
                    "username": u.username,
                    "name": u.get_full_name(),
                    "email": u.email,
                    "phone": u.phone,
                    "role": u.role,
                    "role_label": u.get_role_display(),
                    "linked_to": (u.hospital.name if u.hospital_id else (u.doctor_profile.name if hasattr(u, "doctor_profile") else "")),
                    "is_active": u.is_active,
                    "date_joined": u.date_joined,
                    "last_login": u.last_login,
                }
                for u in qs[:300]
            ]
        )
