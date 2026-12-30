from django.contrib import admin

from .models import Follow


@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    list_display = ("user", "doctor", "hospital", "created_at")
    search_fields = ("user__username", "doctor__name", "hospital__name")
