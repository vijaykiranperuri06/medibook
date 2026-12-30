from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import HealthProfile, User


class HealthProfileInline(admin.StackedInline):
    model = HealthProfile
    extra = 0
    can_delete = False


@admin.register(User)
class MediBookUserAdmin(UserAdmin):
    list_display = ("username", "email", "first_name", "last_name", "role", "hospital", "phone", "is_staff")
    list_filter = ("role", "is_staff", "is_active")
    fieldsets = UserAdmin.fieldsets + (
        ("MediBook", {"fields": ("role", "hospital", "phone", "address", "date_of_birth")}),
    )
    inlines = [HealthProfileInline]


@admin.register(HealthProfile)
class HealthProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "gender",
        "blood_group",
        "diabetes",
        "hypertension",
        "thyroid",
        "asthma",
        "heart_disease",
        "kidney_disease",
        "high_cholesterol",
        "arthritis",
        "updated_at",
    )
    list_filter = ("blood_group", "diabetes", "hypertension", "thyroid", "asthma", "heart_disease")
    search_fields = ("user__username", "user__first_name", "user__last_name")
