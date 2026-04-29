from rest_framework import serializers

from apps.payouts.models import Payout
from apps.payouts.services import serialize_payout


class CreatePayoutSerializer(serializers.Serializer):
    amount_paise = serializers.IntegerField(min_value=1)
    bank_account_id = serializers.UUIDField()
    client_reference = serializers.CharField(required=False, allow_blank=True, max_length=128)
    metadata = serializers.JSONField(required=False)


class PayoutSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)
    bank_account_id = serializers.UUIDField(source="bank_account.public_id", read_only=True)
    merchant = serializers.CharField(source="merchant.code", read_only=True)
    destination_label = serializers.CharField(read_only=True)
    destination_handle = serializers.CharField(read_only=True)
    reference = serializers.CharField(source="client_reference", read_only=True)
    timeline = serializers.SerializerMethodField()

    class Meta:
        model = Payout
        fields = [
            "id",
            "public_id",
            "merchant",
            "bank_account_id",
            "amount_paise",
            "destination_label",
            "destination_handle",
            "reference",
            "status",
            "failure_code",
            "failure_reason",
            "bank_reference",
            "attempt_count",
            "created_at",
            "updated_at",
            "processing_started_at",
            "completed_at",
            "failed_at",
            "timeline",
        ]
        read_only_fields = fields

    def get_timeline(self, payout: Payout) -> list[dict]:
        return serialize_payout(payout)["timeline"]
