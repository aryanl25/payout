from django.shortcuts import get_object_or_404
from rest_framework import mixins, status, viewsets
from rest_framework.response import Response

from apps.common.exceptions import IdempotencyConflict, InsufficientBalance, InvalidBankAccount
from apps.merchants.selectors import get_active_merchant_from_request
from apps.payouts.models import Payout
from apps.payouts.serializers import CreatePayoutSerializer, PayoutSerializer
from apps.payouts.services import create_payout


class PayoutViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    serializer_class = PayoutSerializer
    lookup_field = "public_id"

    def get_queryset(self):
        merchant = get_active_merchant_from_request(self.request)
        return (
            Payout.objects.select_related("merchant", "bank_account")
            .filter(merchant=merchant)
            .order_by("-created_at")
        )

    def create(self, request, *args, **kwargs):
        serializer = CreatePayoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        idempotency_key = request.headers.get("Idempotency-Key")
        if not idempotency_key:
            return Response(
                {"error": "missing_idempotency_key", "message": "Idempotency-Key header is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        merchant = get_active_merchant_from_request(request)
        try:
            result = create_payout(
                merchant=merchant,
                idempotency_key=idempotency_key,
                amount_paise=serializer.validated_data["amount_paise"],
                bank_account_public_id=str(serializer.validated_data["bank_account_id"]),
                client_reference=serializer.validated_data.get("client_reference", ""),
                metadata=serializer.validated_data.get("metadata") or {},
            )
        except IdempotencyConflict as exc:
            return Response(
                {"error": "idempotency_conflict", "message": str(exc)},
                status=status.HTTP_409_CONFLICT,
            )
        except InsufficientBalance as exc:
            return Response(
                {"error": "insufficient_funds", "message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except InvalidBankAccount as exc:
            return Response(
                {"error": "invalid_bank_account", "message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        response = Response(result.body, status=result.status_code)
        response["Idempotent-Replay"] = "true" if result.replayed else "false"
        return response

    def retrieve(self, request, *args, **kwargs):
        merchant = get_active_merchant_from_request(request)
        payout = get_object_or_404(
            Payout.objects.select_related("merchant", "bank_account"),
            merchant=merchant,
            public_id=kwargs["public_id"],
        )
        return Response(PayoutSerializer(payout).data)
