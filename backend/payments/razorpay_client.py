"""
Thin, dependency-light Razorpay client.

Docs: https://razorpay.com/docs/api/  (Orders, Payments, Refunds, Webhooks)

Keys are read from settings (which read them from environment variables or backend/.env):
    RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET, RAZORPAY_WEBHOOK_SECRET
Use TEST keys (rzp_test_...) while developing. Never commit real keys to git.
"""
import hashlib
import hmac

import requests
from django.conf import settings

API_BASE = "https://api.razorpay.com/v1"
TIMEOUT = 15


class RazorpayError(Exception):
    pass


def is_enabled() -> bool:
    return bool(settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET)


def _auth():
    return (settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)


def _request(method, path, **kwargs):
    try:
        response = requests.request(method, f"{API_BASE}{path}", auth=_auth(), timeout=TIMEOUT, **kwargs)
    except requests.RequestException as exc:
        raise RazorpayError(f"Could not reach Razorpay: {exc}") from exc
    if response.status_code >= 400:
        try:
            message = response.json().get("error", {}).get("description") or response.text
        except ValueError:
            message = response.text
        raise RazorpayError(f"Razorpay error ({response.status_code}): {message}")
    return response.json()


def to_paise(amount) -> int:
    """Razorpay amounts are in the smallest currency unit (paise for INR)."""
    return int(round(float(amount) * 100))


def create_order(amount, receipt: str, notes: dict | None = None) -> dict:
    return _request(
        "POST",
        "/orders",
        json={
            "amount": to_paise(amount),
            "currency": settings.PAYMENT_CURRENCY,
            "receipt": receipt[:40],
            "notes": notes or {},
        },
    )


def fetch_payment(payment_id: str) -> dict:
    return _request("GET", f"/payments/{payment_id}")


def refund(payment_id: str, amount=None) -> dict:
    body = {"amount": to_paise(amount)} if amount is not None else {}
    return _request("POST", f"/payments/{payment_id}/refund", json=body)


def verify_payment_signature(order_id: str, payment_id: str, signature: str) -> bool:
    """Checkout returns signature = HMAC_SHA256(order_id + "|" + payment_id, key_secret)."""
    if not (order_id and payment_id and signature):
        return False
    expected = hmac.new(
        settings.RAZORPAY_KEY_SECRET.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_webhook_signature(body: bytes, signature: str) -> bool:
    """Webhooks are signed with the separate webhook secret you set in the Razorpay dashboard."""
    secret = settings.RAZORPAY_WEBHOOK_SECRET
    if not (secret and signature):
        return False
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
