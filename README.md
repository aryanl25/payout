# Playto Payout Engine

Money should move like a locked database row: calmly, once, and with receipts.

This is a greenfield Django + React implementation of the Playto payout challenge. The interesting parts are not the buttons. The interesting parts are the ledger invariant, the merchant lock, idempotent request replay, and the worker that can fail without losing or duplicating funds.

## What To Inspect First

- `backend/apps/ledger/selectors.py` derives balances from PostgreSQL aggregation.
- `backend/apps/payouts/services.py` owns payout creation, idempotency, locking, state transitions, and retry exhaustion.
- `backend/apps/payouts/tests/test_services.py` covers idempotency, failure refunds, state-machine rejection, retry exhaustion, and a PostgreSQL-only concurrent overdraft test.
- `EXPLAINER.md` pastes the core query/lock/idempotency/state-machine snippets.

## Stack

- Backend: Django, DRF, PostgreSQL, Celery, Redis
- Frontend: React, Tailwind, TanStack Query
- Local infra: Docker Compose
- Challenge auth: `X-Merchant-Id`, seeded with `demo-merchant`

## Quick Start

```powershell
Copy-Item .env.example .env
docker compose --env-file .env up --build
```

Open:

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000/api/v1/`

The backend container runs migrations and `seed_demo` on startup.

## Local Backend Without Docker

```powershell
python -m pip install -e .\backend[dev]
cd backend
python manage.py migrate
python manage.py seed_demo
python manage.py runserver 0.0.0.0:8000
```

In another shell:

```powershell
cd backend
celery -A config worker --loglevel=info
celery -A config beat --loglevel=info
```

## Local Frontend Without Docker

```powershell
cd frontend
npm install
npm run dev -- --host 0.0.0.0 --port 3000
```

Set these if you are not using `.env.example`:

```powershell
$env:VITE_API_BASE_URL = "http://localhost:8000"
$env:VITE_MERCHANT_ID = "demo-merchant"
```

## API Examples

List dashboard data:

```powershell
Invoke-RestMethod `
  -Headers @{ "X-Merchant-Id" = "demo-merchant" } `
  http://localhost:8000/api/v1/dashboard/
```

Create a payout:

```powershell
$body = @{
  amount_paise = 10000
  bank_account_id = "<bank account public_id from dashboard>"
  client_reference = "manual-demo"
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Headers @{
    "X-Merchant-Id" = "demo-merchant"
    "Idempotency-Key" = [guid]::NewGuid().ToString()
  } `
  -ContentType "application/json" `
  -Body $body `
  http://localhost:8000/api/v1/payouts/
```

## Tests

Backend:

```powershell
cd backend
python -m pytest
```

The true concurrent overdraft test is marked PostgreSQL-only. SQLite can prove the service shape; PostgreSQL proves the lock.

Frontend:

```powershell
cd frontend
npm run test
npm run build
```

## Seed Data

`python manage.py seed_demo` creates:

- 3 merchants
- active INR bank accounts
- visible credit history
- one completed payout
- one failed payout with funds returned
- one processing payout

Use `X-Merchant-Id: demo-merchant` for the primary demo.

## AI-Native Note

AI can summarize the audit trail. It cannot authorize a payout. Memory is for context; PostgreSQL is for money. The docs include an AI audit showing a bad pattern caught and replaced with database-backed locking and replay semantics.
