from dataclasses import dataclass

from django.db.models import Sum
from django.db.models.functions import Coalesce

from apps.ledger.models import LedgerEntry


@dataclass(frozen=True)
class MerchantBalance:
    available_paise: int = 0
    held_paise: int = 0

    @property
    def total_paise(self) -> int:
        return self.available_paise + self.held_paise


def get_merchant_balance(merchant_id: int) -> MerchantBalance:
    totals = LedgerEntry.objects.filter(merchant_id=merchant_id).aggregate(
        available=Coalesce(Sum("available_delta_paise"), 0),
        held=Coalesce(Sum("held_delta_paise"), 0),
    )
    return MerchantBalance(
        available_paise=int(totals["available"] or 0),
        held_paise=int(totals["held"] or 0),
    )
