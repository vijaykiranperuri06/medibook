from rest_framework.routers import SimpleRouter

from .views import DoctorViewSet, HospitalViewSet, SpecialtyViewSet

router = SimpleRouter()
router.register("specialties", SpecialtyViewSet, basename="specialty")
router.register("hospitals", HospitalViewSet, basename="hospital")
router.register("doctors", DoctorViewSet, basename="doctor")

urlpatterns = router.urls
