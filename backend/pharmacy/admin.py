from django.contrib import admin

from .models import CartItem, Medicine, MedicineCategory, Order, OrderItem


@admin.register(MedicineCategory)
class MedicineCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "icon")


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "manufacturer", "price", "mrp", "stock", "requires_prescription")
    list_filter = ("category", "requires_prescription")
    search_fields = ("name", "composition", "manufacturer")
    list_editable = ("price", "stock")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("medicine", "medicine_name", "quantity", "price")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "total", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("user__username", "address")
    list_editable = ("status",)
    inlines = [OrderItemInline]


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ("user", "medicine", "quantity", "added_at")
