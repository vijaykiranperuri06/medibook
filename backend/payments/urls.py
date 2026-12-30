from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import PaymentViewSet, RazorpayWebhookView

router = SimpleRouter()
router.register("payments", PaymentViewSet, basename="payment")

urlpatterns = [
    path("payments/razorpay/webhook/", RazorpayWebhookView.as_view(), name="razorpay-webhook"),
    *router.urls,
]
