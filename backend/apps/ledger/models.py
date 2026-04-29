from django.db import models
from django.db.models import Q

from apps.common.models import TimeStampedModel


class LedgerEntryType(models.TextChoices):
    CUSTOMER_PAYMENT = "customer_payment", "Customer Payment"
    PAYOUT_HOLD = "payout_hold", "Payout Hold"
    PAYOUT_COMPLETED = "payout_completed", "Payout Completed"
    PAYOUT_FAILED = "payout_failed", "Payout Failed"


class LedgerEntry(TimeStampedModel):
    merchant = models.ForeignKey("merchants.Merchant", on_delete=models.PROTECT, related_name="ledger_entries")
    payout = models.ForeignKey(
        "payouts.Payout",
        on_delete=models.PROTECT,
        related_name="ledger_entries",
        null=True,
        blank=True,
    )
    entry_type = models.CharField(max_length=32, choices=LedgerEntryType.choices)
    amount_paise = models.BigIntegerField()
    available_delta_paise = models.BigIntegerField(default=0)
    held_delta_paise = models.BigIntegerField(default=0)
    reference = models.CharField(max_length=128, blank=True)
    description = models.CharField(max_length=255, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [
            models.Index(fields=["merchant", "entry_type"]),
            models.Index(fields=["payout", "entry_type"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount_paise__gt=0),
                name="ledger_entry_amount_positive",
            ),
            models.CheckConstraint(
                condition=~(Q(available_delta_paise=0) & Q(held_delta_paise=0)),
                name="ledger_entry_has_balance_effect",
            ),
            models.UniqueConstraint(
                fields=["payout", "entry_type"],
                condition=Q(entry_type=LedgerEntryType.PAYOUT_HOLD),
                name="unique_payout_hold_entry",
            ),
            models.UniqueConstraint(
                fields=["payout", "entry_type"],
                condition=Q(entry_type=LedgerEntryType.PAYOUT_COMPLETED),
                name="unique_payout_completed_entry",
            ),
            models.UniqueConstraint(
                fields=["payout", "entry_type"],
                condition=Q(entry_type=LedgerEntryType.PAYOUT_FAILED),
                name="unique_payout_failed_entry",
            ),
        ]

    def __str__(self) -> str:
        return (
            f"{self.merchant.code}:{self.entry_type}:"
            f"available={self.available_delta_paise}:held={self.held_delta_paise}"
        )
