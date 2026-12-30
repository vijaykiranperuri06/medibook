import uuid

from django.conf import settings
from django.db import models

from appointments.models import Appointment
from pharmacy.models import Order


def make_transaction_id():
    return "MBTXN" + uuid.uuid4().hex[:12].upper()


class Payment(models.Model):
    """
    A payment for an appointment or a medicine order.

    gateway = "razorpay"  -> real Razorpay Checkout (test or live keys), verified by signature.
    gateway = "simulated" -> used automatically when no Razorpay keys are configured (demo mode).
    Card / bank details never touch this server: Razorpay collects them on its own secure page.
    """

    PURPOSE_CHOICES = [("appointment", "Doctor appointment"), ("order", "Medicine order")]
    GATEWAY_CHOICES = [("razorpay", "Razorpay"), ("simulated", "Simulated (demo)")]
    METHOD_CHOICES = [
        ("upi", "UPI"),
        ("card", "Card"),
        ("netbanking", "Net banking"),
        ("wallet", "Wallet"),
        ("emi", "EMI"),
        ("paylater", "Pay later"),
        ("cod", "Cash on delivery"),
    ]
    STATUS_CHOICES = [
        ("created", "Awaiting payment"),
        ("success", "Paid"),
        ("failed", "Failed"),
        ("cod_pending", "Pay on delivery"),
        ("refunded", "Refunded"),
        ("refund_pending", "Refund pending"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payments")
    purpose = models.CharField(max_length=20, choices=PURPOSE_CHOICES)
    appointment = models.ForeignKey(
        Appointment, null=True, blank=True, on_delete=models.SET_NULL, related_name="payments"
    )
    order = models.ForeignKey(Order, null=True, blank=True, on_delete=models.SET_NULL, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    gateway = models.CharField(max_length=20, choices=GATEWAY_CHOICES, default="simulated")
    method = models.CharField(max_length=20, choices=METHOD_CHOICES, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="created", db_index=True)
    transaction_id = models.CharField(max_length=40, unique=True, default=make_transaction_id)
    failure_reason = models.CharField(max_length=255, blank=True)

    razorpay_order_id = models.CharField(max_length=40, blank=True, db_index=True)
    razorpay_payment_id = models.CharField(max_length=40, blank=True)
    razorpay_signature = models.CharField(max_length=128, blank=True)
    razorpay_refund_id = models.CharField(max_length=40, blank=True)

    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.transaction_id} - ₹{self.amount} ({self.status})"

    @property
    def target(self):
        return self.appointment if self.purpose == "appointment" else self.order
