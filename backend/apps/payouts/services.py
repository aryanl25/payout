from __future__ import annotations

import json
import random
from dataclasses import dataclass
from datetime import timedelta
from hashlib import sha256

from django.db import transaction
from django.utils import timezone

from apps.common.exceptions import IdempotencyConflict, InsufficientBalance, InvalidBankAccount
from apps.ledger.selectors import get_merchant_balance
from apps.ledger.services import capture_hold, place_hold, release_hold
from apps.merchants.models import BankAccount, Merchant, MerchantStatus
from apps.payouts.models import IdempotencyRecord, Payout, PayoutStatus
from apps.payouts.state_machine import ensure_transition

MAX_ATTEMPTS = 3
STALE_PROCESSING_SECONDS = 30


@dataclass(frozen=True)
class PayoutCreateResult:
    body: dict
    status_code: int
    replayed: bool
    payout: Payout | None = None


def build_request_hash(payload: dict) -> str:
    canonical_payload = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return sha256(canonical_payload.encode("utf-8")).hexdigest()


def serialize_payout(payout: Payout) -> dict:
    return {
        "id": str(payout.public_id),
        "public_id": str(payout.public_id),
        "merchant": payout.merchant.code,
        "bank_account_id": str(payout.bank_account.public_id),
        "amount_paise": str(payout.amount_paise),
        "destination_label": payout.destination_label,
        "destination_handle": payout.destination_handle,
        "reference": payout.client_reference,
        "status": payout.status,
        "status_message": payout.failure_reason,
        "failure_code": payout.failure_code,
        "failure_reason": payout.failure_reason,
        "bank_reference": payout.bank_reference,
        "attempt_count": payout.attempt_count,
        "created_at": payout.created_at.isoformat() if payout.created_at else "",
        "updated_at": payout.updated_at.isoformat() if payout.updated_at else "",
        "processing_started_at": payout.processing_started_at.isoformat() if payout.processing_started_at else None,
        "completed_at": payout.completed_at.isoformat() if payout.completed_at else None,
        "failed_at": payout.failed_at.isoformat() if payout.failed_at else None,
        "timeline": build_payout_timeline(payout),
    }


def build_payout_timeline(payout: Payout) -> list[dict]:
    events = [
        {
            "id": f"{payout.public_id}:created",
            "label": "Payout requested",
            "at": payout.created_at.isoformat() if payout.created_at else "",
            "detail": "Funds moved from available balance into held balance.",
        }
    ]
    if payout.processing_started_at:
        events.append(
            {
                "id": f"{payout.public_id}:processing",
                "label": "Processing",
                "at": payout.processing_started_at.isoformat(),
                "detail": f"Bank simulation attempt {payout.attempt_count}.",
            }
        )
    if payout.completed_at:
        events.append(
            {
                "id": f"{payout.public_id}:completed",
                "label": "Completed",
                "at": payout.completed_at.isoformat(),
                "detail": "Held funds were settled to the bank account.",
            }
        )
    if payout.failed_at:
        events.append(
            {
                "id": f"{payout.public_id}:failed",
                "label": "Failed",
                "at": payout.failed_at.isoformat(),
                "detail": payout.failure_reason or "Held funds were returned to available balance.",
            }
        )
    return events


def _response_for_insufficient_balance(*, merchant: Merchant, amount_paise: int, available_paise: int) -> dict:
    return {
        "error": "insufficient_funds",
        "message": (
            f"Merchant {merchant.code} has {available_paise} paise available; "
            f"{amount_paise} paise was requested."
        ),
        "available_paise": str(available_paise),
        "requested_paise": str(amount_paise),
    }


def _idempotency_expiry() -> timezone.datetime:
    ttl_hours = 24
    return timezone.now() + timedelta(hours=ttl_hours)


def _enqueue_payout_safely(payout_public_id: str) -> None:
    from apps.payouts.tasks import process_payout

    try:
        process_payout.delay(payout_public_id)
    except Exception:
        # The committed payout remains pending and Celery beat can recover it via
        # process_due_payouts. Broker outages should not roll back a valid ledger hold.
        pass


@transaction.atomic
def create_payout(
    *,
    merchant: Merchant,
    idempotency_key: str,
    amount_paise: int,
    bank_account_public_id: str,
    client_reference: str = "",
    metadata: dict | None = None,
    enqueue: bool = True,
) -> PayoutCreateResult:
    if amount_paise <= 0:
        raise ValueError("Payout amount must be positive.")
    if not idempotency_key:
        raise ValueError("Idempotency key is required.")

    locked_merchant = Merchant.objects.select_for_update().get(pk=merchant.pk)
    if locked_merchant.status != MerchantStatus.ACTIVE:
        raise InsufficientBalance("Merchant is not active for payouts.")

    try:
        bank_account = BankAccount.objects.select_related("merchant").get(
            public_id=bank_account_public_id,
            merchant=locked_merchant,
            is_active=True,
        )
    except BankAccount.DoesNotExist as exc:
        raise InvalidBankAccount("Bank account is not active for this merchant.") from exc
    payload = {
        "amount_paise": amount_paise,
        "bank_account_id": str(bank_account.public_id),
        "client_reference": client_reference,
        "metadata": metadata or {},
    }
    request_hash = build_request_hash(payload)

    existing_idempotency = (
        IdempotencyRecord.objects.select_for_update()
        .select_related("payout", "payout__merchant", "payout__bank_account")
        .filter(merchant=locked_merchant, key=idempotency_key)
        .first()
    )
    if existing_idempotency:
        if existing_idempotency.expires_at <= timezone.now():
            existing_idempotency.delete()
            existing_idempotency = None

    if existing_idempotency:
        if existing_idempotency.request_hash != request_hash:
            raise IdempotencyConflict(
                "Idempotency-Key already used with a different payout payload."
            )
        return PayoutCreateResult(
            body=existing_idempotency.response_body,
            status_code=existing_idempotency.status_code,
            replayed=True,
            payout=existing_idempotency.payout,
        )

    balance = get_merchant_balance(locked_merchant.id)
    if balance.available_paise < amount_paise:
        body = _response_for_insufficient_balance(
            merchant=locked_merchant,
            amount_paise=amount_paise,
            available_paise=balance.available_paise,
        )
        IdempotencyRecord.objects.create(
            merchant=locked_merchant,
            key=idempotency_key,
            request_hash=request_hash,
            status_code=400,
            response_body=body,
            expires_at=_idempotency_expiry(),
        )
        return PayoutCreateResult(body=body, status_code=400, replayed=False)

    payout = Payout.objects.create(
        merchant=locked_merchant,
        bank_account=bank_account,
        amount_paise=amount_paise,
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        client_reference=client_reference,
        status=PayoutStatus.PENDING,
        metadata=metadata or {},
    )
    place_hold(
        merchant=locked_merchant,
        payout=payout,
        amount_paise=amount_paise,
        metadata={"event": "payout_created"},
    )
    body = serialize_payout(payout)
    IdempotencyRecord.objects.create(
        merchant=locked_merchant,
        key=idempotency_key,
        request_hash=request_hash,
        status_code=201,
        response_body=body,
        payout=payout,
        expires_at=_idempotency_expiry(),
    )

    if enqueue:
        transaction.on_commit(lambda: _enqueue_payout_safely(str(payout.public_id)))

    return PayoutCreateResult(body=body, status_code=201, replayed=False, payout=payout)


def _backoff_for_attempt(attempt_count: int) -> timezone.datetime:
    seconds = STALE_PROCESSING_SECONDS * (2 ** max(attempt_count - 1, 0))
    return timezone.now() + timedelta(seconds=seconds)


@transaction.atomic
def claim_payout_for_processing(payout_public_id: str) -> Payout | None:
    now = timezone.now()
    payout = (
        Payout.objects.select_for_update()
        .select_related("merchant", "bank_account")
        .filter(public_id=payout_public_id)
        .first()
    )
    if not payout:
        return None
    if payout.status == PayoutStatus.PENDING:
        ensure_transition(payout.status, PayoutStatus.PROCESSING)
        payout.status = PayoutStatus.PROCESSING
        payout.attempt_count = 1
        payout.processing_started_at = now
        payout.next_attempt_at = now + timedelta(seconds=STALE_PROCESSING_SECONDS)
        payout.save(
            update_fields=[
                "status",
                "attempt_count",
                "processing_started_at",
                "next_attempt_at",
                "updated_at",
            ]
        )
        return payout
    if payout.status == PayoutStatus.PROCESSING and payout.next_attempt_at and payout.next_attempt_at <= now:
        if payout.attempt_count >= MAX_ATTEMPTS:
            return payout
        payout.attempt_count += 1
        payout.processing_started_at = now
        payout.next_attempt_at = _backoff_for_attempt(payout.attempt_count)
        payout.save(
            update_fields=[
                "attempt_count",
                "processing_started_at",
                "next_attempt_at",
                "updated_at",
            ]
        )
        return payout
    return None


def simulate_processor_outcome(payout: Payout) -> str:
    forced = payout.metadata.get("force_outcome")
    if forced in {"success", "failed", "hang"}:
        return forced
    roll = random.random()
    if roll < 0.70:
        return "success"
    if roll < 0.90:
        return "failed"
    return "hang"


@transaction.atomic
def mark_payout_completed(payout_public_id: str) -> Payout:
    payout = Payout.objects.select_for_update().select_related("merchant", "bank_account").get(public_id=payout_public_id)
    ensure_transition(payout.status, PayoutStatus.COMPLETED)
    if payout.status == PayoutStatus.COMPLETED:
        return payout
    capture_hold(
        merchant=payout.merchant,
        payout=payout,
        amount_paise=payout.amount_paise,
        metadata={"event": "payout_completed"},
    )
    payout.status = PayoutStatus.COMPLETED
    payout.completed_at = timezone.now()
    payout.bank_reference = payout.bank_reference or f"SIM-{str(payout.public_id)[:8].upper()}"
    payout.next_attempt_at = None
    payout.save(
        update_fields=[
            "status",
            "completed_at",
            "bank_reference",
            "next_attempt_at",
            "updated_at",
        ]
    )
    return payout


@transaction.atomic
def mark_payout_failed(payout_public_id: str, *, reason: str, code: str = "provider_failed") -> Payout:
    payout = Payout.objects.select_for_update().select_related("merchant", "bank_account").get(public_id=payout_public_id)
    ensure_transition(payout.status, PayoutStatus.FAILED)
    if payout.status == PayoutStatus.FAILED:
        return payout
    release_hold(
        merchant=payout.merchant,
        payout=payout,
        amount_paise=payout.amount_paise,
        metadata={"event": "payout_failed", "code": code},
    )
    payout.status = PayoutStatus.FAILED
    payout.failure_code = code
    payout.failure_reason = reason
    payout.failed_at = timezone.now()
    payout.next_attempt_at = None
    payout.save(
        update_fields=[
            "status",
            "failure_code",
            "failure_reason",
            "failed_at",
            "next_attempt_at",
            "updated_at",
        ]
    )
    return payout


def process_claimed_payout(payout_public_id: str) -> str:
    payout = claim_payout_for_processing(payout_public_id)
    if not payout:
        current = Payout.objects.filter(public_id=payout_public_id).first()
        return current.status if current else "missing"
    if payout.status != PayoutStatus.PROCESSING:
        return payout.status
    outcome = simulate_processor_outcome(payout)
    if outcome == "success":
        return mark_payout_completed(str(payout.public_id)).status
    if outcome == "failed":
        return mark_payout_failed(
            str(payout.public_id),
            reason="Simulated bank failure; funds returned.",
            code="simulated_bank_failure",
        ).status
    return payout.status


@transaction.atomic
def fail_retry_exhausted_payout(payout_public_id: str) -> Payout | None:
    payout = (
        Payout.objects.select_for_update()
        .select_related("merchant", "bank_account")
        .filter(public_id=payout_public_id, status=PayoutStatus.PROCESSING)
        .first()
    )
    if not payout or payout.attempt_count < MAX_ATTEMPTS:
        return None
    if payout.next_attempt_at and payout.next_attempt_at > timezone.now():
        return None
    return mark_payout_failed(
        str(payout.public_id),
        reason="Bank settlement stayed in processing beyond retry budget; funds returned.",
        code="retry_exhausted",
    )
