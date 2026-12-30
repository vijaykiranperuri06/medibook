from django.urls import path

from accounts.views import HealthProfileView

from . import views

urlpatterns = [
    # Patient
    path("patient/dashboard/", views.PatientDashboardView.as_view()),
    path("patient/health-profile/", HealthProfileView.as_view()),
    # Doctor
    path("doctor/dashboard/", views.DoctorDashboardView.as_view()),
    path("doctor/appointments/", views.DoctorAppointmentsView.as_view()),
    path("doctor/appointments/<int:pk>/", views.DoctorConsultationView.as_view()),
    path("doctor/appointments/<int:pk>/<str:action>/", views.DoctorConsultationView.as_view()),
    path("doctor/settings/", views.DoctorSettingsView.as_view()),
    # Hospital admin
    path("hospital-admin/dashboard/", views.HospitalDashboardView.as_view()),
    path("hospital-admin/settings/", views.HospitalSettingsView.as_view()),
    # Pharmacy store
    path("store/dashboard/", views.StoreDashboardView.as_view()),
    path("store/orders/", views.StoreOrdersView.as_view()),
    path("store/orders/<int:pk>/status/", views.StoreOrderStatusView.as_view()),
    path("store/inventory/", views.StoreInventoryView.as_view()),
    path("store/inventory/<int:pk>/", views.StoreInventoryView.as_view()),
    # Platform admin
    path("platform/dashboard/", views.PlatformDashboardView.as_view()),
    path("platform/users/", views.PlatformUsersView.as_view()),
]
