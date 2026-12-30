from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission


class HasRole(BasePermission):
    """Allow only logged-in users whose role is in `roles`."""

    roles = ()
    message = "Your account type can't access this page."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role in self.roles)


def role_permission(*roles):
    return type(f"Is_{'_'.join(roles)}", (HasRole,), {"roles": roles})


IsPatient = role_permission("patient")
IsDoctor = role_permission("doctor")
IsHospitalAdmin = role_permission("hospital_admin")
IsPharmacist = role_permission("pharmacist")
IsPlatformAdmin = role_permission("admin")


def require_patient(user):
    """Booking, cart and checkout are only for patient accounts."""
    if getattr(user, "role", None) != "patient":
        raise PermissionDenied("Please log in with a patient account to do this.")
