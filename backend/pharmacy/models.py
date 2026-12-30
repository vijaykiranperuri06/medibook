import re
from decimal import Decimal

from django.conf import settings
from django.db import models

FREE_DELIVERY_ABOVE = Decimal("499")
DELIVERY_FEE = Decimal("40")
MAX_QTY_PER_ITEM = 20


def delivery_fee_for(subtotal: Decimal) -> Decimal:
    if subtotal <= 0 or subtotal >= FREE_DELIVERY_ABOVE:
        return Decimal("0")
    return DELIVERY_FEE


class MedicineCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    icon = models.CharField(max_length=8, default="💊")

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "medicine categories"

    def __str__(self):
        return self.name


class Medicine(models.Model):
    name = models.CharField(max_length=200)
    category = models.ForeignKey(MedicineCategory, on_delete=models.PROTECT, related_name="medicines")
    manufacturer = models.CharField(max_length=150)
    composition = models.CharField(max_length=255, blank=True)
    pack_size = models.CharField(max_length=100, help_text="e.g. Strip of 10 tablets")
    price = models.DecimalField(max_digits=8, decimal_places=2)
    mrp = models.DecimalField(max_digits=8, decimal_places=2)
    stock = models.PositiveIntegerField(default=100)
    requires_prescription = models.BooleanField(default=False)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def units(self):
        """(count, unit) from the pack size, e.g. 'Strip of 15 tablets' -> (15, 'tablet')."""
        m = re.search(r"(\d+)\s*(tablets?|capsules?|sachets?|strips?)", self.pack_size or "", re.I)
        if not m or int(m.group(1)) <= 1:
            return None, None
        return int(m.group(1)), m.group(2).lower().rstrip("s")

    @property
    def unit_price(self):
        count, _ = self.units
        return round(self.price / count, 2) if count else None

    @property
    def unit_label(self):
        return self.units[1]

    @property
    def composition_key(self):
        """Normalised salt + strength, used to find substitutes with the same composition."""
        return " ".join(sorted(re.findall(r"[a-z]+|\d+", (self.composition or "").lower())))

    def alternatives(self):
        key = self.composition_key
        if not key:
            return []
        others = Medicine.objects.select_related("category").exclude(pk=self.pk)
        return [m for m in others if m.composition_key == key]

    @property
    def discount_percent(self):
        if self.mrp and self.mrp > self.price:
            return int(round((self.mrp - self.price) / self.mrp * 100))
        return 0


class CartItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cart_items")
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE, related_name="cart_items")
    quantity = models.PositiveSmallIntegerField(default=1)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["added_at"]
        constraints = [models.UniqueConstraint(fields=["user", "medicine"], name="unique_cart_item")]

    @property
    def line_total(self):
        return self.medicine.price * self.quantity


class Order(models.Model):
    STATUS_CHOICES = [
        ("pending_payment", "Pending payment"),
        ("placed", "Placed"),
        ("shipped", "Shipped"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    ]
    CANCELLABLE = ["pending_payment", "placed"]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="orders")
    address = models.TextField()
    phone = models.CharField(max_length=15, blank=True)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    delivery_fee = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("0"))
    total = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending_payment")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.id} by {self.user}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    medicine = models.ForeignKey(Medicine, on_delete=models.PROTECT, related_name="order_items")
    medicine_name = models.CharField(max_length=200)  # snapshot at time of order
    quantity = models.PositiveSmallIntegerField()
    price = models.DecimalField(max_digits=8, decimal_places=2)  # unit price at time of order

    @property
    def line_total(self):
        return self.price * self.quantity
