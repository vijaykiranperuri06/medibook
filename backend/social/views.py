from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from hospitals.models import Doctor, Hospital
from hospitals.serializers import DoctorSerializer, HospitalSerializer

from .models import Follow


class FollowListView(APIView):
    """GET /api/follows/ -> {"doctors": [...], "hospitals": [...]} that I follow."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        follows = request.user.follows.select_related(
            "doctor__specialty", "doctor__hospital", "hospital"
        ).prefetch_related("hospital__specialties")
        ctx = {"request": request}
        doctors = [f.doctor for f in follows if f.doctor_id]
        hospitals = [f.hospital for f in follows if f.hospital_id]
        return Response(
            {
                "doctors": DoctorSerializer(doctors, many=True, context=ctx).data,
                "hospitals": HospitalSerializer(hospitals, many=True, context=ctx).data,
            }
        )


class ToggleFollowView(APIView):
    """POST /api/follows/toggle/ with {"doctor": id} or {"hospital": id} -> follow / unfollow."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        doctor_id = request.data.get("doctor")
        hospital_id = request.data.get("hospital")
        if bool(doctor_id) == bool(hospital_id):
            return Response(
                {"detail": "Send either 'doctor' or 'hospital' (exactly one)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if doctor_id:
            target = get_object_or_404(Doctor, pk=doctor_id)
            lookup = {"doctor": target}
        else:
            target = get_object_or_404(Hospital, pk=hospital_id)
            lookup = {"hospital": target}

        existing = Follow.objects.filter(user=request.user, **lookup).first()
        if existing:
            existing.delete()
            following = False
        else:
            Follow.objects.create(user=request.user, **lookup)
            following = True

        return Response({"following": following, "follower_count": target.followers.count()})
