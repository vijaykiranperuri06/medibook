from datetime import datetime

from decimal import Decimal, InvalidOperation

from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Doctor, Hospital, Specialty
from .serializers import (
    DoctorSerializer,
    HospitalDetailSerializer,
    HospitalSerializer,
    SpecialtySerializer,
)


class SpecialtyViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/specialties/"""

    queryset = Specialty.objects.all()
    serializer_class = SpecialtySerializer
    permission_classes = [permissions.AllowAny]


class HospitalViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/hospitals/?search=&city=&specialty=   and   GET /api/hospitals/<id>/"""

    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = Hospital.objects.prefetch_related("specialties")
        params = self.request.query_params
        search = params.get("search", "").strip()
        if search:
            qs = qs.filter(
                Q(name__icontains=search) | Q(city__icontains=search) | Q(address__icontains=search)
            )
        if params.get("city"):
            qs = qs.filter(city__iexact=params["city"])
        if params.get("specialty"):
            qs = qs.filter(specialties__id=params["specialty"]).distinct()
        return qs

    def get_serializer_class(self):
        return HospitalDetailSerializer if self.action == "retrieve" else HospitalSerializer

    @action(detail=False, methods=["get"])
    def cities(self, request):
        """GET /api/hospitals/cities/ -> ["Bengaluru", "Hyderabad", ...]"""
        cities = sorted(set(Hospital.objects.values_list("city", flat=True)))
        return Response(cities)


class DoctorViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/doctors/?search=&specialty=&hospital=&city=   and   GET /api/doctors/<id>/"""

    serializer_class = DoctorSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = Doctor.objects.select_related("specialty", "hospital")
        params = self.request.query_params
        search = params.get("search", "").strip()
        if search:
            qs = qs.filter(
                Q(name__icontains=search)
                | Q(specialty__name__icontains=search)
                | Q(hospital__name__icontains=search)
                | Q(qualification__icontains=search)
            )
        if params.get("specialty"):
            qs = qs.filter(specialty_id=params["specialty"])
        if params.get("hospital"):
            qs = qs.filter(hospital_id=params["hospital"])
        if params.get("city"):
            qs = qs.filter(hospital__city__iexact=params["city"])
        if params.get("max_fee"):
            try:
                qs = qs.filter(consultation_fee__lte=Decimal(params["max_fee"]))
            except (InvalidOperation, ValueError):
                pass
        if params.get("min_experience", "").isdigit():
            qs = qs.filter(experience_years__gte=int(params["min_experience"]))
        qs = qs.annotate(n_reviews=Count("reviews"), n_recommend=Count("reviews", filter=Q(reviews__would_recommend=True)))

        sort = params.get("sort", "")
        if sort == "fee_low":
            qs = qs.order_by("consultation_fee", "-rating")
        elif sort == "fee_high":
            qs = qs.order_by("-consultation_fee", "-rating")
        elif sort == "experience":
            qs = qs.order_by("-experience_years", "-rating")
        elif sort == "rating":
            qs = qs.order_by("-rating", "-review_count")
        return qs

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        # "Available today" (Practo-style): keep doctors with a free slot left today
        if request.query_params.get("available_today") in ("1", "true"):
            today = timezone.localdate().isoformat()
            response.data = [d for d in response.data if d.get("next_available") == today]
        return response

    @action(detail=True, methods=["get"])
    def reviews(self, request, pk=None):
        """GET /api/doctors/<id>/reviews/ -> patient feedback + rating breakdown."""
        from appointments.models import Review
        from appointments.serializers import ReviewSerializer
        from django.db.models import Avg, Count

        doctor = self.get_object()
        reviews = Review.objects.filter(doctor=doctor).select_related("patient")
        stats = reviews.aggregate(
            explanation=Avg("explanation_rating"),
            wait_time=Avg("wait_time_rating"),
            facility=Avg("facility_rating"),
            total=Count("id"),
            recommend=Count("id", filter=Q(would_recommend=True)),
        )
        breakdown = {str(star): 0 for star in range(5, 0, -1)}
        for row in reviews.values("rating").annotate(n=Count("id")):
            breakdown[str(row["rating"])] = row["n"]
        total = stats["total"] or 0
        return Response(
            {
                "rating": doctor.rating,
                "review_count": total,
                "recommend_percent": round(stats["recommend"] * 100 / total) if total else None,
                "averages": {
                    "explanation": round(stats["explanation"] or 0, 1),
                    "wait_time": round(stats["wait_time"] or 0, 1),
                    "facility": round(stats["facility"] or 0, 1),
                },
                "breakdown": breakdown,
                "reviews": ReviewSerializer(reviews[:20], many=True).data,
            }
        )

    @action(detail=True, methods=["get"])
    def slots(self, request, pk=None):
        """GET /api/doctors/<id>/slots/?date=YYYY-MM-DD -> available time slots for that day."""
        from appointments.models import Appointment  # avoid circular import

        doctor = self.get_object()
        raw_date = request.query_params.get("date")
        try:
            day = datetime.strptime(raw_date, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            return Response({"detail": "Pass ?date=YYYY-MM-DD"}, status=400)

        today = timezone.localdate()
        now_time = timezone.localtime().time()
        works = doctor.works_on(day) and day >= today

        slots = []
        if works:
            booked = set(
                Appointment.objects.filter(
                    doctor=doctor, date=day, status__in=Appointment.ACTIVE_STATUSES
                ).values_list("time", flat=True)
            )
            for slot in doctor.all_slots():
                is_past = day == today and slot <= now_time
                slots.append({"time": slot.strftime("%H:%M"), "available": slot not in booked and not is_past})

        return Response({"date": day.isoformat(), "works_on_day": works, "slots": slots})
