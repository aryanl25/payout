from celery import shared_task
from django.db import transaction
from django.utils import timezone

from apps.payouts.models import Payout, PayoutStatus
from apps.payouts.services import fail_retry_exhausted_payout, process_claimed_payout


@shared_task
def process_payout(payout_public_id: str) -> str:
    return process_claimed_payout(payout_public_id)


@shared_task
def process_due_payouts(limit: int = 25) -> int:
    now = timezone.now()
    claimed_ids: list[str] = []
    with transaction.atomic():
        due = (
            Payout.objects.select_for_update(skip_locked=True)
            .filter(status=PayoutStatus.PENDING)
            .order_by("created_at")[:limit]
        )
        claimed_ids.extend(str(payout.public_id) for payout in due)

    with transaction.atomic():
        stale = (
            Payout.objects.select_for_update(skip_locked=True)
            .filter(
                status=PayoutStatus.PROCESSING,
                next_attempt_at__lte=now,
                attempt_count__lt=3,
            )
            .order_by("next_attempt_at")[:limit]
        )
        claimed_ids.extend(str(payout.public_id) for payout in stale)

    for payout_id in claimed_ids:
        process_payout.delay(payout_id)
    return len(claimed_ids)


@shared_task
def fail_retry_exhausted_payouts(limit: int = 25) -> int:
    now = timezone.now()
    exhausted_ids = list(
        Payout.objects.filter(
            status=PayoutStatus.PROCESSING,
            next_attempt_at__lte=now,
            attempt_count__gte=3,
        )
        .order_by("next_attempt_at")
        .values_list("public_id", flat=True)[:limit]
    )
    count = 0
    for payout_id in exhausted_ids:
        if fail_retry_exhausted_payout(str(payout_id)):
            count += 1
    return count
