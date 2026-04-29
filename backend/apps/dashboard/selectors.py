from django.db.models import Count, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone

from apps.ledger.models import LedgerEntry
from apps.ledger.selectors import get_merchant_balance
from apps.merchants.models import Merchant
from apps.merchants.serializers import BankAccountSerializer
from apps.payouts.models import Payout, PayoutStatus
from apps.payouts.services import serialize_payout


def _serialize_ledger_entry(entry: LedgerEntry) -> dict:
    amount = entry.available_delta_paise + entry.held_delta_paise
    if entry.entry_type == "payout_hold":
        amount = entry.available_delta_paise
    direction = "credit" if amount >= 0 else "debit"
    return {
        "id": str(entry.id),
        "created_at": entry.created_at.isoformat(),
        "type": entry.entry_type,
        "description": entry.description or entry.get_entry_type_display(),
        "amount_paise": str(amount),
        "direction": direction,
        "status": entry.payout.status if entry.payout_id else "completed",
    }


def get_merchant_dashboard_snapshot(merchant: Merchant) -> dict:
    balance = get_merchant_balance(merchant.id)
    today = timezone.localdate()
    active_count = Payout.objects.filter(
        merchant=merchant,
        status__in=[PayoutStatus.PENDING, PayoutStatus.PROCESSING],
    ).count()
    paid_today = (
        Payout.objects.filter(merchant=merchant, status=PayoutStatus.COMPLETED, completed_at__date=today)
        .aggregate(total=Coalesce(Sum("amount_paise"), 0))["total"]
        or 0
    )
    failed_today_count = Payout.objects.filter(
        merchant=merchant,
        status=PayoutStatus.FAILED,
        failed_at__date=today,
    ).count()
    recent_ledger = (
        LedgerEntry.objects.select_related("payout")
        .filter(merchant=merchant)
        .order_by("-created_at", "-id")[:10]
    )
    payouts = (
        Payout.objects.select_related("merchant", "bank_account")
        .filter(merchant=merchant)
        .order_by("-created_at")[:20]
    )
    return {
        "merchant": {
            "public_id": str(merchant.public_id),
            "code": merchant.code,
            "name": merchant.name,
            "status": merchant.status,
        },
        "bank_accounts": BankAccountSerializer(
            merchant.bank_accounts.filter(is_active=True),
            many=True,
        ).data,
        "summary": {
            "available_paise": str(balance.available_paise),
            "held_paise": str(balance.held_paise),
            "processing_paise": str(balance.held_paise),
            "reserved_paise": str(balance.held_paise),
            "total_paise": str(balance.total_paise),
            "paid_today_paise": str(paid_today),
            "failed_today_count": failed_today_count,
            "active_payout_count": active_count,
        },
        "recent_ledger": [_serialize_ledger_entry(entry) for entry in recent_ledger],
        "payouts": [serialize_payout(payout) for payout in payouts],
        "status_counts": list(
            Payout.objects.filter(merchant=merchant).values("status").annotate(count=Count("id"))
        ),
    }
