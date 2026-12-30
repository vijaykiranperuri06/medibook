import json
import logging

from django.shortcuts import get_object_or_404
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from appointments.models import Appointment
from pharmacy.models import Order

from . import razorpay_client
from .models import Payment
from .serializers import (
    ConfirmPaymentSerializer,
    CreatePaymentSerializer,
    FailedRazorpaySerializer,
    PaymentSerializer,
    VerifyRazorpaySerializer,
)
from .services import mark_failed, mark_paid

logger = logging.getLogger(__name__)


class PaymentViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """
    GET  /api/payments/                  -> my payment history
    POST /api/payments/                  -> start a payment {purpose: appointment|order, object_id}
    GET  /api/payments/<id>/
    POST /api/payments/<id>/verify/      -> Razorpay: verify checkout signature
    POST /api/payments/<id>/failed/      -> Razorpay: record a failed attempt
    POST /api/payments/<id>/confirm/     -> Cash on delivery (always) or simulated gateway (demo mode only)
    """

    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user).select_related("appointment__doctor", "order", "user")

    def create(self, request):
        data = CreatePaymentSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        purpose = data.validated_data["purpose"]
        object_id = data.validated_data["object_id"]

        if purpose == "appointment":
            target = get_object_or_404(Appointment, pk=object_id, patient=request.user)
            amount, lookup = target.fee, {"appointment": target}
        else:
            target = get_object_or_404(Order, pk=object_id, user=request.user)
            amount, lookup = target.total, {"order": target}

        if target.status != "pending_payment":
            return Response({"detail": "This has already been paid for or was cancelled."}, status=status.HTTP_400_BAD_REQUEST)

        gateway = "razorpay" if razorpay_client.is_enabled() else "simulated"

        # Re-use an unfinished payment so retries don't create duplicates
        payment = Payment.objects.filter(
            user=request.user, purpose=purpose, status__in=["created", "failed"], **lookup
        ).first()
        if payment is None:
            payment = Payment(user=request.user, purpose=purpose, amount=amount, **lookup)
        payment.status = "created"
        payment.failure_reason = ""

        if gateway == "razorpay":
            # A new Razorpay order is needed if we have none yet, or the amount/gateway changed
            if not payment.razorpay_order_id or payment.amount != amount or payment.gateway != "razorpay":
                try:
                    rp_order = razorpay_client.create_order(
                        amount,
                        receipt=payment.transaction_id,
                        notes={"purpose": purpose, "object_id": str(object_id), "user": request.user.username},
                    )
                except razorpay_client.RazorpayError as exc:
                    logger.error("Razorpay order creation failed: %s", exc)
                    return Response(
                        {"detail": "Payment gateway is unavailable right now. Please try again in a minute."},
                        status=status.HTTP_502_BAD_GATEWAY,
                    )
                payment.razorpay_order_id = rp_order["id"]
        payment.gateway = gateway
        payment.amount = amount
        payment.save()
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)

    def _ensure_payable(self, payment):
        if payment.status not in ("created", "failed"):
            return Response({"detail": "This payment was already processed."}, status=status.HTTP_400_BAD_REQUEST)
        target = payment.target
        if target is None or target.status != "pending_payment":
            return Response(
                {"detail": "This booking or order is no longer awaiting payment."}, status=status.HTTP_400_BAD_REQUEST
            )
        return None

    @action(detail=True, methods=["post"])
    def verify(self, request, pk=None):
        payment = self.get_object()
        if payment.gateway != "razorpay":
            return Response({"detail": "Not a Razorpay payment."}, status=status.HTTP_400_BAD_REQUEST)
        data = VerifyRazorpaySerializer(data=request.data)
        data.is_valid(raise_exception=True)
        v = data.validated_data

        if payment.status == "success" and payment.razorpay_payment_id == v["razorpay_payment_id"]:
            return Response(PaymentSerializer(payment).data)  # already verified (e.g. by webhook)
        error = self._ensure_payable(payment)
        if error:
            return error

        if v["razorpay_order_id"] != payment.razorpay_order_id or not razorpay_client.verify_payment_signature(
            v["razorpay_order_id"], v["razorpay_payment_id"], v["razorpay_signature"]
        ):
            mark_failed(payment, "Payment signature verification failed.")
            return Response(
                {"detail": "We couldn't verify this payment. If money was debited it will be refunded automatically."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Best effort: record which method the patient used (upi / card / netbanking / wallet ...)
        method = ""
        try:
            method = razorpay_client.fetch_payment(v["razorpay_payment_id"]).get("method", "")
        except razorpay_client.RazorpayError:
            pass

        mark_paid(
            payment,
            method=method,
            razorpay_payment_id=v["razorpay_payment_id"],
            razorpay_signature=v["razorpay_signature"],
        )
        return Response(PaymentSerializer(payment).data)

    @action(detail=True, methods=["post"])
    def failed(self, request, pk=None):
        payment = self.get_object()
        data = FailedRazorpaySerializer(data=request.data)
        data.is_valid(raise_exception=True)
        mark_failed(payment, data.validated_data.get("reason") or "Payment was not completed.")
        return Response(PaymentSerializer(payment).data)

    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        payment = self.get_object()
        data = ConfirmPaymentSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        method = data.validated_data["method"]
        outcome = data.validated_data["outcome"]

        error = self._ensure_payable(payment)
        if error:
            return error

        if method == "cod":
            if payment.purpose != "order":
                return Response(
                    {"detail": "Cash on delivery is only available for medicine orders."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            payment.method = "cod"
            payment.status = "cod_pending"
            payment.save()
            order = payment.order
            order.status = "placed"
            order.save(update_fields=["status", "updated_at"])
            return Response(PaymentSerializer(payment).data)

        # Online payments can only be "confirmed" by the simulated gateway (demo mode).
        # With Razorpay enabled, the only way to mark a payment paid is a verified signature.
        if payment.gateway != "simulated":
            return Response(
                {"detail": "Please complete this payment using Razorpay Checkout."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if outcome == "success":
            mark_paid(payment, method=method)
        else:
            payment.method = method
            mark_failed(payment, "Payment was declined by the test gateway (simulated failure).")
        return Response(PaymentSerializer(payment).data)


class RazorpayWebhookView(APIView):
    """
    POST /api/payments/razorpay/webhook/
    Server-to-server notifications from Razorpay. Makes sure a payment is recorded even if the
    patient closes the browser right after paying. Configure in Razorpay Dashboard -> Webhooks
    with events: payment.captured, payment.failed, refund.processed.
    """

    authentication_classes = []
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        body = request.body
        signature = request.headers.get("X-Razorpay-Signature", "")
        if not razorpay_client.verify_webhook_signature(body, signature):
            return Response({"detail": "Invalid signature"}, status=status.HTTP_400_BAD_REQUEST)

        event = json.loads(body.decode() or "{}")
        name = event.get("event", "")
        entity = event.get("payload", {}).get("payment", {}).get("entity", {})
        order_id = entity.get("order_id")
        payment = Payment.objects.filter(razorpay_order_id=order_id).first() if order_id else None

        if payment and name in ("payment.captured", "order.paid") and payment.status in ("created", "failed"):
            mark_paid(payment, method=entity.get("method", ""), razorpay_payment_id=entity.get("id", ""))
        elif payment and name == "payment.failed":
            mark_failed(payment, entity.get("error_description") or "Payment failed")
        elif name == "refund.processed":
            refund = event.get("payload", {}).get("refund", {}).get("entity", {})
            Payment.objects.filter(razorpay_payment_id=refund.get("payment_id")).update(
                status="refunded", razorpay_refund_id=refund.get("id", "")
            )
        return Response({"status": "ok"})
