from django.db import transaction
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.permissions import require_patient
from payments.services import refund_payments

from .models import Appointment, Review
from .serializers import AppointmentSerializer, ReviewSerializer


class AppointmentViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """
    Patient's own appointments.

    GET  /api/appointments/                -> my appointments
    POST /api/appointments/                -> book {doctor, date, time, reason}
    GET  /api/appointments/<id>/
    POST /api/appointments/<id>/cancel/
    POST /api/appointments/<id>/review/    -> feedback after a completed visit
    """

    serializer_class = AppointmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Appointment.objects.filter(patient=self.request.user).select_related(
            "doctor__specialty", "doctor__hospital", "review", "review__patient"
        )

    def create(self, request, *args, **kwargs):
        require_patient(request.user)  # check the role before validating the booking
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        doctor = serializer.validated_data["doctor"]
        serializer.save(patient=self.request.user, fee=doctor.consultation_fee, status="pending_payment")

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        appointment = self.get_object()
        if appointment.status not in Appointment.ACTIVE_STATUSES:
            return Response({"detail": "Only upcoming appointments can be cancelled."}, status=status.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            appointment.status = "cancelled"
            appointment.save(update_fields=["status", "updated_at"])
        refund_payments(appointment.payments.all())
        return Response(self.get_serializer(appointment).data)

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        appointment = self.get_object()
        if appointment.status != "completed":
            return Response(
                {"detail": "You can leave feedback once the consultation is completed."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if Review.objects.filter(appointment=appointment).exists():
            return Response({"detail": "You've already reviewed this visit."}, status=status.HTTP_400_BAD_REQUEST)

        serializer = ReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(appointment=appointment, patient=request.user, doctor=appointment.doctor)
        appointment.refresh_from_db()
        return Response(self.get_serializer(appointment).data, status=status.HTTP_201_CREATED)
