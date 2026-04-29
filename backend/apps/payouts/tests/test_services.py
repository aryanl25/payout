import threading
from datetime import timedelta

import pytest
from django.db import connection
from django.utils import timezone

from apps.common.exceptions import IdempotencyConflict, InvalidPayoutTransition
from apps.dashboard.selectors import get_merchant_dashboard_snapshot
from apps.ledger.models import LedgerEntry, LedgerEntryType
from apps.ledger.selectors import get_merchant_balance
from apps.ledger.services import record_funding
from apps.merchants.models import BankAccount, Merchant
from apps.payouts.models import IdempotencyRecord, Payout, PayoutStatus
from apps.payouts.services import (
    claim_payout_for_processing,
    create_payout,
    fail_retry_exhausted_payout,
    mark_payout_completed,
    mark_payout_failed,
)


def make_merchant(*, code="merchant", balance=100_000):
    merchant = Merchant.objects.create(code=code, name=f"{code} Pvt Ltd")
    bank_account = BankAccount.objects.create(
        merchant=merchant,
        label="Primary",
        account_holder_name=merchant.name,
        account_number_last4="1234",
        ifsc="PLAY0000001",
    )
    record_funding(merchant=merchant, amount_paise=balance, reference=f"{code}-opening")
    return merchant, bank_account


@pytest.mark.django_db(transaction=True)
def test_create_payout_places_hold_and_is_idempotent():
    merchant, bank_account = make_merchant(code="merchant-1", balance=100_000)

    result = create_payout(
        merchant=merchant,
        idempotency_key="idem-1",
        amount_paise=60_000,
        bank_account_public_id=str(bank_account.public_id),
        enqueue=False,
    )
    replay = create_payout(
        merchant=merchant,
        idempotency_key="idem-1",
        amount_paise=60_000,
        bank_account_public_id=str(bank_account.public_id),
        enqueue=False,
    )

    balance = get_merchant_balance(merchant.id)

    assert result.status_code == 201
    assert replay.replayed is True
    assert replay.body == result.body
    assert Payout.objects.count() == 1
    assert balance.available_paise == 40_000
    assert balance.held_paise == 60_000
    assert LedgerEntry.objects.filter(entry_type=LedgerEntryType.PAYOUT_HOLD).count() == 1


@pytest.mark.django_db(transaction=True)
def test_expired_idempotency_key_can_be_reused():
    merchant, bank_account = make_merchant(code="merchant-expire", balance=100_000)
    first = create_payout(
        merchant=merchant,
        idempotency_key="idem-expired",
        amount_paise=10_000,
        bank_account_public_id=str(bank_account.public_id),
        enqueue=False,
    )
    IdempotencyRecord.objects.filter(merchant=merchant, key="idem-expired").update(
        expires_at=timezone.now() - timedelta(seconds=1)
    )

    second = create_payout(
        merchant=merchant,
        idempotency_key="idem-expired",
        amount_paise=10_000,
        bank_account_public_id=str(bank_account.public_id),
        enqueue=False,
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert second.replayed is False
    assert first.body["id"] != second.body["id"]
    assert Payout.objects.count() == 2
    assert IdempotencyRecord.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_create_payout_rejects_payload_mismatch_on_reused_idempotency_key():
    merchant, bank_account = make_merchant(code="merchant-2", balance=100_000)
    create_payout(
        merchant=merchant,
        idempotency_key="idem-2",
        amount_paise=10_000,
        bank_account_public_id=str(bank_account.public_id),
        enqueue=False,
    )

    with pytest.raises(IdempotencyConflict):
        create_payout(
            merchant=merchant,
            idempotency_key="idem-2",
            amount_paise=20_000,
            bank_account_public_id=str(bank_account.public_id),
            enqueue=False,
        )


@pytest.mark.django_db(transaction=True)
def test_create_payout_stores_replayable_insufficient_funds_response():
    merchant, bank_account = make_merchant(code="merchant-3", balance=5_000)

    result = create_payout(
        merchant=merchant,
        idempotency_key="idem-3",
        amount_paise=10_000,
        bank_account_public_id=str(bank_account.public_id),
        enqueue=False,
    )
    replay = create_payout(
        merchant=merchant,
        idempotency_key="idem-3",
        amount_paise=10_000,
        bank_account_public_id=str(bank_account.public_id),
        enqueue=False,
    )

    assert result.status_code == 400
    assert result.body["error"] == "insufficient_funds"
    assert replay.replayed is True
    assert replay.body == result.body
    assert Payout.objects.count() == 0
    assert IdempotencyRecord.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_completed_payout_consumes_hold_and_failure_returns_funds_once():
    merchant, bank_account = make_merchant(code="merchant-4", balance=100_000)
    completed = create_payout(
        merchant=merchant,
        idempotency_key="completed",
        amount_paise=30_000,
        bank_account_public_id=str(bank_account.public_id),
        enqueue=False,
    ).payout
    failed = create_payout(
        merchant=merchant,
        idempotency_key="failed",
        amount_paise=20_000,
        bank_account_public_id=str(bank_account.public_id),
        enqueue=False,
    ).payout

    claim_payout_for_processing(str(completed.public_id))
    mark_payout_completed(str(completed.public_id))
    claim_payout_for_processing(str(failed.public_id))
    mark_payout_failed(str(failed.public_id), reason="bank said no", code="provider_failed")
    mark_payout_failed(str(failed.public_id), reason="bank said no", code="provider_failed")

    balance = get_merchant_balance(merchant.id)

    assert balance.available_paise == 70_000
    assert balance.held_paise == 0
    assert LedgerEntry.objects.filter(payout=failed, entry_type=LedgerEntryType.PAYOUT_FAILED).count() == 1


@pytest.mark.django_db(transaction=True)
def test_state_machine_blocks_failed_to_completed():
    merchant, bank_account = make_merchant(code="merchant-5", balance=50_000)
    payout = create_payout(
        merchant=merchant,
        idempotency_key="failed",
        amount_paise=10_000,
        bank_account_public_id=str(bank_account.public_id),
        enqueue=False,
    ).payout
    claim_payout_for_processing(str(payout.public_id))
    mark_payout_failed(str(payout.public_id), reason="bank said no", code="provider_failed")

    with pytest.raises(InvalidPayoutTransition):
        mark_payout_completed(str(payout.public_id))


@pytest.mark.django_db(transaction=True)
def test_retry_exhaustion_returns_funds_once():
    merchant, bank_account = make_merchant(code="merchant-6", balance=50_000)
    payout = create_payout(
        merchant=merchant,
        idempotency_key="hang",
        amount_paise=10_000,
        bank_account_public_id=str(bank_account.public_id),
        metadata={"force_outcome": "hang"},
        enqueue=False,
    ).payout
    claim_payout_for_processing(str(payout.public_id))
    payout.refresh_from_db()
    payout.attempt_count = 3
    payout.next_attempt_at = payout.created_at
    payout.save(update_fields=["attempt_count", "next_attempt_at", "updated_at"])

    fail_retry_exhausted_payout(str(payout.public_id))
    fail_retry_exhausted_payout(str(payout.public_id))
    payout.refresh_from_db()
    balance = get_merchant_balance(merchant.id)

    assert payout.status == PayoutStatus.FAILED
    assert balance.available_paise == 50_000
    assert balance.held_paise == 0
    assert LedgerEntry.objects.filter(payout=payout, entry_type=LedgerEntryType.PAYOUT_FAILED).count() == 1


@pytest.mark.django_db(transaction=True)
def test_dashboard_balance_matches_db_aggregate():
    merchant, bank_account = make_merchant(code="merchant-7", balance=100_000)
    create_payout(
        merchant=merchant,
        idempotency_key="hold",
        amount_paise=25_000,
        bank_account_public_id=str(bank_account.public_id),
        enqueue=False,
    )

    snapshot = get_merchant_dashboard_snapshot(merchant)
    balance = get_merchant_balance(merchant.id)

    assert snapshot["summary"]["available_paise"] == str(balance.available_paise)
    assert snapshot["summary"]["held_paise"] == str(balance.held_paise)


@pytest.mark.skipif(connection.vendor != "postgresql", reason="select_for_update concurrency proof requires PostgreSQL")
@pytest.mark.django_db(transaction=True)
def test_concurrent_overdraft_allows_exactly_one_payout():
    merchant, bank_account = make_merchant(code="merchant-8", balance=10_000)
    results = []

    def attempt(key):
        local_merchant = Merchant.objects.get(pk=merchant.pk)
        local_bank = BankAccount.objects.get(pk=bank_account.pk)
        results.append(
            create_payout(
                merchant=local_merchant,
                idempotency_key=key,
                amount_paise=6_000,
                bank_account_public_id=str(local_bank.public_id),
                enqueue=False,
            ).status_code
        )

    threads = [threading.Thread(target=attempt, args=(f"idem-{i}",)) for i in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    balance = get_merchant_balance(merchant.id)

    assert sorted(results) == [201, 400]
    assert Payout.objects.count() == 1
    assert balance.available_paise == 4_000
    assert balance.held_paise == 6_000
