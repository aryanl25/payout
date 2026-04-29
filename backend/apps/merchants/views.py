from rest_framework import mixins, viewsets

from apps.merchants.models import Merchant
from apps.merchants.serializers import MerchantSerializer


class MerchantViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Merchant.objects.all().order_by("name")
    serializer_class = MerchantSerializer
    lookup_field = "code"

