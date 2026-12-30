"""Payment business rules shared by appointments, orders, the store dashboard and webhooks."""
import logging

from django.db import transaction
from django.utils import timezone

from . import razorpay_client

logger = logging.getLogger(__name__)


def mark_paid(payment, *, method=None, razorpay_payment_id=None, razorpay_signature=None):
    """Mark a payment successful and confirm the appointment / place the order it pays for."""
    with transaction.atomic():
        payment.status = "success"
        payment.failure_reason = ""
        if method:
            payment.method = method
        if razorpay_payment_id:
            payment.razorpay_payment_id = razorpay_payment_id
        if razorpay_signature:
            payment.razorpay_signature = razorpay_signature
        payment.paid_at = timezone.now()
        payment.save()

        target = payment.target
        if target is not None and target.status == "pending_payment":
            target.status = "confirmed" if payment.purpose == "appointment" else "placed"
            target.save(update_fields=["status", "updated_at"])
    return payment


def mark_failed(payment, reason):
    if payment.status in ("created", "failed"):
        payment.status = "failed"
        payment.failure_reason = (reason or "Payment failed")[:255]
        payment.save(update_fields=["status", "failure_reason", "updated_at"])
    return payment


def refund_payments(payments):
    """
    Refund every successful payment in `payments` (used when a booking/order is cancelled).
    Razorpay payments are refunded through the Razorpay API; simulated ones are marked refunded.
    """
    for payment in payments.filter(status="success"):
        if payment.gateway == "razorpay" and payment.razorpay_payment_id:
            try:
                data = razorpay_client.refund(payment.razorpay_payment_id)
                payment.razorpay_refund_id = data.get("id", "")
                payment.status = "refunded"
            except razorpay_client.RazorpayError as exc:
                logger.warning("Refund failed for %s: %s", payment.transaction_id, exc)
                payment.status = "refund_pending"
                payment.failure_reason = str(exc)[:255]
        else:
            payment.status = "refunded"
        payment.save()
