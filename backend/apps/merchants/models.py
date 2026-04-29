import uuid

from django.db import models

from apps.common.models import TimeStampedModel


class MerchantStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    DISABLED = "disabled", "Disabled"


class Merchant(TimeStampedModel):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    code = models.SlugField(max_length=64, unique=True)
    name = models.CharField(max_length=255)
    status = models.CharField(
        max_length=16,
        choices=MerchantStatus.choices,
        default=MerchantStatus.ACTIVE,
    )
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.code} ({self.name})"


class BankAccount(TimeStampedModel):
    public_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    merchant = models.ForeignKey(
        Merchant,
        on_delete=models.PROTECT,
        related_name="bank_accounts",
    )
    label = models.CharField(max_length=120)
    account_holder_name = models.CharField(max_length=255)
    account_number_last4 = models.CharField(max_length=4)
    ifsc = models.CharField(max_length=16)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["label"]
        indexes = [models.Index(fields=["merchant", "is_active"])]
        constraints = [
            models.UniqueConstraint(
                fields=["merchant", "label"],
                name="unique_bank_account_label_per_merchant",
            )
        ]

    def __str__(self) -> str:
        return f"{self.merchant.code}:{self.label}"
