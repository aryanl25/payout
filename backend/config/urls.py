from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.dashboard.views import DashboardViewSet
from apps.merchants.views import MerchantViewSet
from apps.payouts.views import PayoutViewSet

router = DefaultRouter()
router.register("merchants", MerchantViewSet, basename="merchant")
router.register("payouts", PayoutViewSet, basename="payout")
router.register("dashboard", DashboardViewSet, basename="dashboard")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include(router.urls)),
]
