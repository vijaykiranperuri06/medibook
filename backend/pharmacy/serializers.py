from rest_framework import serializers

from .models import MAX_QTY_PER_ITEM, CartItem, Medicine, MedicineCategory, Order, OrderItem


class MedicineCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = MedicineCategory
        fields = ["id", "name", "icon"]


class MedicineSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_icon = serializers.CharField(source="category.icon", read_only=True)
    discount_percent = serializers.ReadOnlyField()
    unit_price = serializers.DecimalField(max_digits=8, decimal_places=2, read_only=True)
    unit_label = serializers.ReadOnlyField()
    alternative_count = serializers.SerializerMethodField()

    def get_alternative_count(self, obj):
        counts = self.context.get("alternative_counts")
        return counts.get(obj.composition_key, 1) - 1 if counts is not None and obj.composition_key else 0

    class Meta:
        model = Medicine
        fields = [
            "id",
            "name",
            "category",
            "category_name",
            "category_icon",
            "manufacturer",
            "composition",
            "pack_size",
            "price",
            "mrp",
            "discount_percent",
            "unit_price",
            "unit_label",
            "alternative_count",
            "stock",
            "requires_prescription",
            "description",
        ]


class CartItemSerializer(serializers.ModelSerializer):
    medicine = MedicineSerializer(read_only=True)
    medicine_id = serializers.PrimaryKeyRelatedField(
        queryset=Medicine.objects.all(), source="medicine", write_only=True
    )
    quantity = serializers.IntegerField(min_value=1, max_value=MAX_QTY_PER_ITEM, default=1)
    line_total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = CartItem
        fields = ["id", "medicine", "medicine_id", "quantity", "line_total"]

    def validate(self, attrs):
        medicine = attrs.get("medicine") or (self.instance.medicine if self.instance else None)
        quantity = attrs.get("quantity", 1)
        if medicine and quantity > medicine.stock:
            raise serializers.ValidationError(f"Only {medicine.stock} left in stock for {medicine.name}.")
        return attrs


class OrderItemSerializer(serializers.ModelSerializer):
    line_total = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    requires_prescription = serializers.BooleanField(source="medicine.requires_prescription", read_only=True)

    class Meta:
        model = OrderItem
        fields = ["id", "medicine", "medicine_name", "quantity", "price", "line_total", "requires_prescription"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    payment_status = serializers.SerializerMethodField()
    payment_method = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = [
            "id",
            "address",
            "phone",
            "subtotal",
            "delivery_fee",
            "total",
            "status",
            "items",
            "payment_status",
            "payment_method",
            "created_at",
        ]
        read_only_fields = fields

    def _payment(self, obj):
        return obj.payments.order_by("-created_at").first()

    def get_payment_status(self, obj):
        payment = self._payment(obj)
        return payment.status if payment else None

    def get_payment_method(self, obj):
        payment = self._payment(obj)
        return payment.method if payment else None
