# Playto Payout Engine Explainer

This is the evidence packet. The UI can be pleasant. The ledger does not vibe.

## 1. The Ledger

Balance is derived from append-only `LedgerEntry` rows. Each row stores the human amount plus exact deltas for available and held balances.

```python
totals = LedgerEntry.objects.filter(merchant_id=merchant_id).aggregate(
    available=Coalesce(Sum("available_delta_paise"), 0),
    held=Coalesce(Sum("held_delta_paise"), 0),
)
```

Customer payments add available funds. Payout requests move funds from available to held. Completed payouts remove held funds. Failed payouts return held funds to available.

I modeled credits and debits as deltas because the database can aggregate the truth without trusting cached balance fields or Python loops over fetched rows.

## 2. The Lock

The payout request path serializes spend attempts per merchant:

```python
locked_merchant = Merchant.objects.select_for_update().get(pk=merchant.pk)
```

Then it computes available balance inside the same transaction and writes the payout plus hold ledger entry before commit.

This relies on PostgreSQL row-level locking. If a merchant has INR 100 and two INR 60 requests arrive together, one transaction holds the merchant row while the other waits. The second request sees the updated ledger after the first commits and is rejected cleanly.

## 3. The Idempotency

Idempotency keys are scoped per merchant in `IdempotencyRecord`:

```python
existing_idempotency = (
    IdempotencyRecord.objects.select_for_update()
    .filter(merchant=locked_merchant, key=idempotency_key)
    .first()
)
```

The record stores the request hash, status code, response body, optional payout, and expiry time. Same key plus same body returns the stored response. Same key plus different body returns `409`.

If request 1 is still in flight, request 2 waits behind the merchant row lock. After request 1 commits, request 2 sees the stored idempotency response and replays it. No duplicate payout is created.

## 4. The State Machine

Legal transitions live in `backend/apps/payouts/state_machine.py`:

```python
ALLOWED_TRANSITIONS = {
    PayoutStatus.PENDING: {PayoutStatus.PROCESSING},
    PayoutStatus.PROCESSING: {PayoutStatus.COMPLETED, PayoutStatus.FAILED},
    PayoutStatus.COMPLETED: set(),
    PayoutStatus.FAILED: set(),
}
```

This blocks `failed -> completed`, `completed -> pending`, and anything backwards. The failure path returns funds in the same transaction as the state transition, and the ledger has a unique guard for one failed-refund entry per payout.

## 5. Retry Logic

The worker claims pending or stale processing payouts with row locks:

```python
Payout.objects.select_for_update(skip_locked=True)
```

Settlement simulation:

- 70 percent success
- 20 percent failure
- 10 percent hang

Hung payouts stay `processing` and become retryable after 30 seconds. Attempts back off exponentially. After 3 attempts, the payout moves to `failed` and funds return exactly once.

## 6. AI Audit

A subtle wrong version suggested during planning was:

```python
balance = sum(entry.delta_paise for entry in merchant.ledger_entries.all())
if balance >= amount:
    create_payout()
```

That looks fine in a demo and fails in production. Two requests can both read the same balance before either writes the hold.

The replacement is:

```python
locked_merchant = Merchant.objects.select_for_update().get(pk=merchant.pk)
balance = get_merchant_balance(locked_merchant.id)
```

The key change is not style. It is authority. The database lock decides who spends first, and the database aggregate decides how much is available.

AI can help explain the trail. It cannot move the money. Prompt injection can write poetry; it does not get a row lock.
