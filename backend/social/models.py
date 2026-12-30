from django.conf import settings
from django.db import models
from django.db.models import Q

from hospitals.models import Doctor, Hospital


class Follow(models.Model):
    """A user following a doctor OR a hospital (exactly one of the two)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="follows")
    doctor = models.ForeignKey(Doctor, null=True, blank=True, on_delete=models.CASCADE, related_name="followers")
    hospital = models.ForeignKey(
        Hospital, null=True, blank=True, on_delete=models.CASCADE, related_name="followers"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "doctor"], name="unique_follow_doctor"),
            models.UniqueConstraint(fields=["user", "hospital"], name="unique_follow_hospital"),
            models.CheckConstraint(
                condition=(
                    Q(doctor__isnull=False, hospital__isnull=True)
                    | Q(doctor__isnull=True, hospital__isnull=False)
                ),
                name="follow_exactly_one_target",
            ),
        ]

    def __str__(self):
        return f"{self.user} follows {self.doctor or self.hospital}"
