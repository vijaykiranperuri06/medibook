from django.contrib import admin

from .models import Doctor, Hospital, Specialty


@admin.register(Specialty)
class SpecialtyAdmin(admin.ModelAdmin):
    list_display = ("name", "icon", "description")
    search_fields = ("name",)


class DoctorInline(admin.TabularInline):
    model = Doctor
    extra = 0
    fields = ("name", "specialty", "consultation_fee", "experience_years", "rating")


@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "rating", "beds", "emergency_available")
    list_filter = ("city", "emergency_available")
    search_fields = ("name", "city", "address")
    filter_horizontal = ("specialties",)
    inlines = [DoctorInline]


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ("name", "specialty", "hospital", "consultation_fee", "experience_years", "rating")
    list_filter = ("specialty", "hospital__city")
    search_fields = ("name", "qualification", "hospital__name")
