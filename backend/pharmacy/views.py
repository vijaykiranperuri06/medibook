from decimal import Decimal

from django.db import transaction
from django.db.models import Q
from rest_framework import mixins, permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from accounts.permissions import require_patient
from payments.services import refund_payments

from .models import (
    FREE_DELIVERY_ABOVE,
    MAX_QTY_PER_ITEM,
    CartItem,
    Medicine,
    MedicineCategory,
    Order,
    OrderItem,
    delivery_fee_for,
)
from .serializers import (
    CartItemSerializer,
    MedicineCategorySerializer,
    MedicineSerializer,
    OrderSerializer,
)


class MedicineCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/medicine-categories/"""

    queryset = MedicineCategory.objects.all()
    serializer_class = MedicineCategorySerializer
    permission_classes = [permissions.AllowAny]


class MedicineViewSet(viewsets.ReadOnlyModelViewSet):
    """GET /api/medicines/?search=&category=   and   GET /api/medicines/<id>/"""

    serializer_class = MedicineSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        qs = Medicine.objects.select_related("category")
        params = self.request.query_params
        search = params.get("search", "").strip()
        if search:
            qs = qs.filter(
                Q(name__icontains=search)
                | Q(composition__icontains=search)
                | Q(manufacturer__icontains=search)
            )
        if params.get("category"):
            qs = qs.filter(category_id=params["category"])
        return qs

    def get_serializer_context(self):
        from collections import Counter

        context = super().get_serializer_context()
        context["alternative_counts"] = Counter(m.composition_key for m in Medicine.objects.only("composition"))
        return context

    @action(detail=True, methods=["get"])
    def alternatives(self, request, pk=None):
        """GET /api/medicines/<id>/alternatives/ -> same composition, cheapest first, with % saved per unit."""
        med = self.get_object()
        base = med.unit_price or med.price
        rows = []
        for alt in sorted(med.alternatives(), key=lambda m: m.unit_price or m.price):
            unit = alt.unit_price or alt.price
            diff = round((unit - base) / base * 100) if base else 0
            data = MedicineSerializer(alt, context=self.get_serializer_context()).data
            data["price_diff_percent"] = diff  # negative = cheaper
            rows.append(data)
        return Response(rows)


def cart_summary(user):
    items = CartItem.objects.filter(user=user).select_related("medicine")
    subtotal = sum((item.line_total for item in items), Decimal("0"))
    delivery = delivery_fee_for(subtotal)
    return {
        "count": sum(item.quantity for item in items),
        "subtotal": f"{subtotal:.2f}",
        "delivery_fee": f"{delivery:.2f}",
        "total": f"{subtotal + delivery:.2f}",
        "free_delivery_above": f"{FREE_DELIVERY_ABOVE:.2f}",
        "needs_prescription": any(item.medicine.requires_prescription for item in items),
    }


class CartViewSet(viewsets.ModelViewSet):
    """
    GET    /api/cart/                 -> items in my cart
    POST   /api/cart/                 -> add {medicine_id, quantity}
    PATCH  /api/cart/<id>/            -> change {quantity}
    DELETE /api/cart/<id>/            -> remove item
    GET    /api/cart/summary/         -> totals
    POST   /api/cart/clear/           -> empty cart
    """

    serializer_class = CartItemSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "patch", "delete"]

    def get_queryset(self):
        return CartItem.objects.filter(user=self.request.user).select_related("medicine__category")

    def create(self, request, *args, **kwargs):
        require_patient(request.user)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        medicine = serializer.validated_data["medicine"]
        quantity = serializer.validated_data.get("quantity", 1)

        item, created = CartItem.objects.get_or_create(
            user=request.user, medicine=medicine, defaults={"quantity": quantity}
        )
        if not created:
            new_qty = min(item.quantity + quantity, MAX_QTY_PER_ITEM)
            if new_qty > medicine.stock:
                raise ValidationError({"detail": f"Only {medicine.stock} left in stock for {medicine.name}."})
            item.quantity = new_qty
            item.save(update_fields=["quantity"])
        return Response(self.get_serializer(item).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"])
    def bulk(self, request):
        """POST /api/cart/bulk/ {items: [{medicine_id, quantity}]} -> used by Siri to add a whole prescription."""
        require_patient(request.user)
        added, skipped = [], []
        for entry in (request.data.get("items") or [])[:20]:
            try:
                medicine = Medicine.objects.get(pk=int(entry.get("medicine_id")))
                quantity = max(1, min(MAX_QTY_PER_ITEM, int(entry.get("quantity", 1))))
            except (Medicine.DoesNotExist, TypeError, ValueError, AttributeError):
                continue
            if medicine.stock <= 0:
                skipped.append(f"{medicine.name} (out of stock)")
                continue
            item = CartItem.objects.filter(user=request.user, medicine=medicine).first()
            current = item.quantity if item else 0
            new_qty = min(current + quantity, MAX_QTY_PER_ITEM, medicine.stock)
            if new_qty <= current:
                skipped.append(f"{medicine.name} (limit reached)")
                continue
            if item:
                item.quantity = new_qty
                item.save(update_fields=["quantity"])
            else:
                CartItem.objects.create(user=request.user, medicine=medicine, quantity=new_qty)
            added.append({"name": medicine.name, "quantity": new_qty})
        return Response({"added": added, "skipped": skipped, "summary": cart_summary(request.user)})

    @action(detail=False, methods=["get"])
    def summary(self, request):
        return Response(cart_summary(request.user))

    @action(detail=False, methods=["post"])
    def clear(self, request):
        self.get_queryset().delete()
        return Response(cart_summary(request.user))


class OrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """
    GET  /api/orders/                -> my orders
    GET  /api/orders/<id>/
    POST /api/orders/checkout/       -> turn my cart into an order {address, phone}
    POST /api/orders/<id>/cancel/
    """

    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related("items")

    @action(detail=False, methods=["post"])
    def checkout(self, request):
        require_patient(request.user)
        address = str(request.data.get("address", "")).strip()
        phone = str(request.data.get("phone", "")).strip()
        if not address:
            raise ValidationError({"address": ["Please enter a delivery address."]})

        cart = list(CartItem.objects.filter(user=request.user).select_related("medicine"))
        if not cart:
            raise ValidationError({"detail": "Your cart is empty."})

        with transaction.atomic():
            # Lock the medicine rows so two people can't buy the last strip at once
            medicines = {
                m.id: m
                for m in Medicine.objects.select_for_update().filter(id__in=[c.medicine_id for c in cart])
            }
            subtotal = Decimal("0")
            for item in cart:
                med = medicines[item.medicine_id]
                if med.stock < item.quantity:
                    raise ValidationError({"detail": f"Only {med.stock} left in stock for {med.name}."})
                subtotal += med.price * item.quantity

            delivery = delivery_fee_for(subtotal)
            order = Order.objects.create(
                user=request.user,
                address=address,
                phone=phone or request.user.phone,
                subtotal=subtotal,
                delivery_fee=delivery,
                total=subtotal + delivery,
                status="pending_payment",
            )
            for item in cart:
                med = medicines[item.medicine_id]
                OrderItem.objects.create(
                    order=order,
                    medicine=med,
                    medicine_name=med.name,
                    quantity=item.quantity,
                    price=med.price,
                )
                med.stock -= item.quantity
                med.save(update_fields=["stock"])
            CartItem.objects.filter(user=request.user).delete()

        return Response(OrderSerializer(order).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        order = self.get_object()
        if order.status not in Order.CANCELLABLE:
            return Response(
                {"detail": "This order can no longer be cancelled."}, status=status.HTTP_400_BAD_REQUEST
            )
        with transaction.atomic():
            for item in order.items.select_related("medicine"):
                item.medicine.stock += item.quantity
                item.medicine.save(update_fields=["stock"])
            order.status = "cancelled"
            order.save(update_fields=["status", "updated_at"])
            order.payments.filter(status="cod_pending").update(status="failed", failure_reason="Order cancelled")
        refund_payments(order.payments.all())
        return Response(OrderSerializer(order).data)
