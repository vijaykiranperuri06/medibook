from rest_framework.routers import SimpleRouter

from .views import CartViewSet, MedicineCategoryViewSet, MedicineViewSet, OrderViewSet

router = SimpleRouter()
router.register("medicine-categories", MedicineCategoryViewSet, basename="medicine-category")
router.register("medicines", MedicineViewSet, basename="medicine")
router.register("cart", CartViewSet, basename="cart")
router.register("orders", OrderViewSet, basename="order")

urlpatterns = router.urls
