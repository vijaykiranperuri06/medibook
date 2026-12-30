from django.contrib import admin

from .models import Appointment, Review


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("id", "patient", "doctor", "date", "time", "status", "fee", "created_at")
    list_filter = ("status", "date", "doctor__specialty", "doctor__hospital")
    search_fields = ("patient__username", "patient__first_name", "doctor__name")
    date_hierarchy = "date"


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("doctor", "patient", "rating", "explanation_rating", "wait_time_rating", "facility_rating", "would_recommend", "created_at")
    list_filter = ("rating", "would_recommend", "doctor__specialty")
    search_fields = ("doctor__name", "patient__username", "comment")
