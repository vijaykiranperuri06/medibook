from django.conf import settings
from rest_framework import serializers

from . import razorpay_client
from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    description = serializers.SerializerMethodField()
    checkout = serializers.SerializerMethodField()
    payer_name = serializers.SerializerMethodField()

    class Meta:
        model = Payment
        fields = [
            "id",
            "purpose",
            "appointment",
            "order",
            "amount",
            "gateway",
            "method",
            "status",
            "transaction_id",
            "razorpay_payment_id",
            "failure_reason",
            "description",
            "checkout",
            "payer_name",
            "paid_at",
            "created_at",
        ]
        read_only_fields = fields

    def get_payer_name(self, obj):
        return obj.user.get_full_name() or obj.user.username

    def get_description(self, obj):
        if obj.purpose == "appointment" and obj.appointment:
            a = obj.appointment
            return f"Consultation with {a.doctor.name} on {a.date:%d %b %Y} at {a.time:%I:%M %p}"
        if obj.purpose == "order" and obj.order:
            count = obj.order.items.count()
            return f"Medicine order #{obj.order.id} ({count} item{'s' if count != 1 else ''})"
        return obj.get_purpose_display()

    def get_checkout(self, obj):
        """Options the browser passes to Razorpay Checkout (only the PUBLIC key id is exposed)."""
        if obj.gateway != "razorpay" or obj.status not in ("created", "failed") or not obj.razorpay_order_id:
            return None
        user = obj.user
        return {
            "key": settings.RAZORPAY_KEY_ID,
            "order_id": obj.razorpay_order_id,
            "amount": razorpay_client.to_paise(obj.amount),
            "currency": settings.PAYMENT_CURRENCY,
            "name": "MediBook",
            "description": self.get_description(obj),
            "prefill": {
                "name": user.get_full_name() or user.username,
                "email": user.email,
                "contact": user.phone,
            },
            "notes": {"transaction_id": obj.transaction_id},
        }


class CreatePaymentSerializer(serializers.Serializer):
    purpose = serializers.ChoiceField(choices=["appointment", "order"])
    object_id = serializers.IntegerField()


class ConfirmPaymentSerializer(serializers.Serializer):
    method = serializers.ChoiceField(choices=["upi", "card", "netbanking", "cod"])
    outcome = serializers.ChoiceField(choices=["success", "failure"], default="success")


class VerifyRazorpaySerializer(serializers.Serializer):
    razorpay_order_id = serializers.CharField()
    razorpay_payment_id = serializers.CharField()
    razorpay_signature = serializers.CharField()


class FailedRazorpaySerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, max_length=255)
    razorpay_payment_id = serializers.CharField(required=False, allow_blank=True)
