from django.db import transaction

from apps.ledger.models import LedgerEntry, LedgerEntryType


def record_funding(*, merchant, amount_paise: int, reference: str, metadata: dict | None = None) -> LedgerEntry:
    if amount_paise <= 0:
        raise ValueError("Funding amount must be positive.")
    return LedgerEntry.objects.create(
        merchant=merchant,
        entry_type=LedgerEntryType.CUSTOMER_PAYMENT,
        amount_paise=amount_paise,
        available_delta_paise=amount_paise,
        held_delta_paise=0,
        reference=reference,
        description="Customer payment credited",
        metadata=metadata or {},
    )


@transaction.atomic
def place_hold(*, merchant, payout, amount_paise: int, metadata: dict | None = None) -> LedgerEntry:
    if amount_paise <= 0:
        raise ValueError("Hold amount must be positive.")
    return LedgerEntry.objects.create(
        merchant=merchant,
        payout=payout,
        entry_type=LedgerEntryType.PAYOUT_HOLD,
        amount_paise=amount_paise,
        available_delta_paise=-amount_paise,
        held_delta_paise=amount_paise,
        reference=str(payout.public_id),
        description="Payout funds held",
        metadata=metadata or {},
    )


@transaction.atomic
def capture_hold(*, merchant, payout, amount_paise: int, metadata: dict | None = None) -> LedgerEntry:
    if amount_paise <= 0:
        raise ValueError("Capture amount must be positive.")
    return LedgerEntry.objects.create(
        merchant=merchant,
        payout=payout,
        entry_type=LedgerEntryType.PAYOUT_COMPLETED,
        amount_paise=amount_paise,
        available_delta_paise=0,
        held_delta_paise=-amount_paise,
        reference=str(payout.public_id),
        description="Payout completed",
        metadata=metadata or {},
    )


@transaction.atomic
def release_hold(*, merchant, payout, amount_paise: int, metadata: dict | None = None) -> LedgerEntry:
    if amount_paise <= 0:
        raise ValueError("Release amount must be positive.")
    return LedgerEntry.objects.create(
        merchant=merchant,
        payout=payout,
        entry_type=LedgerEntryType.PAYOUT_FAILED,
        amount_paise=amount_paise,
        available_delta_paise=amount_paise,
        held_delta_paise=-amount_paise,
        reference=str(payout.public_id),
        description="Payout failed; funds returned",
        metadata=metadata or {},
    )
