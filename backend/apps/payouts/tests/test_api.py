import pytest
from uuid import uuid4
from rest_framework.test import APIClient

from apps.ledger.services import record_funding
from apps.merchants.models import BankAccount, Merchant
from apps.payouts.models import Payout


def make_merchant(*, code="api-merchant", balance=100_000):
    merchant = Merchant.objects.create(code=code, name=f"{code} Pvt Ltd")
    bank_account = BankAccount.objects.create(
        merchant=merchant,
        label="Primary",
        account_holder_name=merchant.name,
        account_number_last4="9876",
        ifsc="PLAY0000002",
    )
    record_funding(merchant=merchant, amount_paise=balance, reference=f"{code}-opening")
    return merchant, bank_account


@pytest.mark.django_db(transaction=True)
def test_payout_api_replays_exact_idempotent_response():
    merchant, bank_account = make_merchant()
    client = APIClient()
    payload = {
        "amount_paise": 25_000,
        "bank_account_id": str(bank_account.public_id),
        "client_reference": "api-idem",
    }
    headers = {
        "HTTP_X_MERCHANT_ID": merchant.code,
        "HTTP_IDEMPOTENCY_KEY": "api-idem-key",
    }

    first = client.post("/api/v1/payouts/", payload, format="json", **headers)
    second = client.post("/api/v1/payouts/", payload, format="json", **headers)

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json() == second.json()
    assert second.headers["Idempotent-Replay"] == "true"
    assert Payout.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_payout_api_rejects_same_key_different_payload():
    merchant, bank_account = make_merchant(code="api-conflict")
    client = APIClient()
    headers = {
        "HTTP_X_MERCHANT_ID": merchant.code,
        "HTTP_IDEMPOTENCY_KEY": "api-conflict-key",
    }

    first = client.post(
        "/api/v1/payouts/",
        {"amount_paise": 10_000, "bank_account_id": str(bank_account.public_id)},
        format="json",
        **headers,
    )
    second = client.post(
        "/api/v1/payouts/",
        {"amount_paise": 20_000, "bank_account_id": str(bank_account.public_id)},
        format="json",
        **headers,
    )

    assert first.status_code == 201
    assert second.status_code == 409
    assert Payout.objects.count() == 1


@pytest.mark.django_db(transaction=True)
def test_payout_api_rejects_unknown_bank_account_cleanly():
    merchant, _bank_account = make_merchant(code="api-invalid-bank")
    client = APIClient()

    response = client.post(
        "/api/v1/payouts/",
        {"amount_paise": 10_000, "bank_account_id": str(uuid4())},
        format="json",
        HTTP_X_MERCHANT_ID=merchant.code,
        HTTP_IDEMPOTENCY_KEY="api-invalid-bank-key",
    )

    assert response.status_code == 400
    assert response.json()["error"] == "invalid_bank_account"
    assert Payout.objects.count() == 0


@pytest.mark.django_db(transaction=True)
def test_dashboard_api_uses_merchant_header_and_returns_bank_accounts():
    merchant, bank_account = make_merchant(code="api-dashboard")
    client = APIClient()

    response = client.get("/api/v1/dashboard/", HTTP_X_MERCHANT_ID=merchant.code)

    assert response.status_code == 200
    payload = response.json()
    assert payload["summary"]["available_paise"] == "100000"
    assert payload["bank_accounts"][0]["id"] == str(bank_account.public_id)
