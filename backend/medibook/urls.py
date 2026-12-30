from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health(request):
    return JsonResponse({"status": "ok", "app": "MediBook API"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", health),
    path("api/auth/", include("accounts.urls")),
    path("api/", include("hospitals.urls")),
    path("api/", include("appointments.urls")),
    path("api/", include("pharmacy.urls")),
    path("api/", include("payments.urls")),
    path("api/", include("social.urls")),
    path("api/", include("dashboards.urls")),
    path("api/", include("assistant.urls")),
]

admin.site.site_header = "MediBook Admin"
admin.site.site_title = "MediBook Admin"
admin.site.index_title = "Manage hospitals, doctors, medicines, orders and payments"
