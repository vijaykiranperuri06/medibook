from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("transaction_id", "user", "purpose", "amount", "gateway", "method", "status", "paid_at", "created_at")
    list_filter = ("status", "gateway", "purpose", "method")
    search_fields = ("transaction_id", "razorpay_order_id", "razorpay_payment_id", "user__username")
    readonly_fields = (
        "transaction_id",
        "razorpay_order_id",
        "razorpay_payment_id",
        "razorpay_signature",
        "razorpay_refund_id",
        "paid_at",
        "created_at",
        "updated_at",
    )
