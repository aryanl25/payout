from rest_framework import serializers

from apps.merchants.models import BankAccount, Merchant


class BankAccountSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="public_id", read_only=True)

    class Meta:
        model = BankAccount
        fields = [
            "id",
            "public_id",
            "label",
            "account_holder_name",
            "account_number_last4",
            "ifsc",
            "is_active",
        ]
        read_only_fields = fields


class MerchantSerializer(serializers.ModelSerializer):
    bank_accounts = BankAccountSerializer(many=True, read_only=True)

    class Meta:
        model = Merchant
        fields = [
            "public_id",
            "code",
            "name",
            "status",
            "bank_accounts",
            "metadata",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["public_id", "created_at", "updated_at"]
