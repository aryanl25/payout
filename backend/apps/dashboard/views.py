from rest_framework import status, viewsets
from rest_framework.response import Response

from apps.dashboard.selectors import get_merchant_dashboard_snapshot
from apps.merchants.selectors import get_active_merchant_from_request


class DashboardViewSet(viewsets.ViewSet):
    def list(self, request):
        merchant = get_active_merchant_from_request(request)
        snapshot = get_merchant_dashboard_snapshot(merchant)
        return Response(snapshot, status=status.HTTP_200_OK)
