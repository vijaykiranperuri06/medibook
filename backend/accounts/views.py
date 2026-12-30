from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from .models import HealthProfile
from .permissions import IsPatient
from .serializers import HealthProfileSerializer, RegisterSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    """POST /api/auth/register/  -> creates a patient account and returns JWT tokens."""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        return Response(
            {"user": UserSerializer(user).data, "access": str(refresh.access_token), "refresh": str(refresh)},
            status=status.HTTP_201_CREATED,
        )


class MeView(generics.RetrieveUpdateAPIView):
    """GET / PATCH /api/auth/me/  -> the logged-in user's account details (any role)."""

    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class HealthProfileView(generics.RetrieveUpdateAPIView):
    """GET / PATCH /api/patient/health-profile/  -> the patient's medical background."""

    serializer_class = HealthProfileSerializer
    permission_classes = [IsPatient]

    def get_object(self):
        profile, _ = HealthProfile.objects.select_related("user").get_or_create(user=self.request.user)
        return profile
