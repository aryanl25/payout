from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ParseError

from apps.merchants.models import Merchant, MerchantStatus


def get_active_merchant_by_code(code: str) -> Merchant:
    return get_object_or_404(Merchant, code=code, status=MerchantStatus.ACTIVE)


def get_active_merchant_from_request(request) -> Merchant:
    merchant_id = request.headers.get("X-Merchant-Id") or request.query_params.get("merchant")
    if not merchant_id:
        raise ParseError("X-Merchant-Id header is required.")
    if len(merchant_id) == 36:
        return get_object_or_404(Merchant, public_id=merchant_id, status=MerchantStatus.ACTIVE)
    return get_active_merchant_by_code(merchant_id)
