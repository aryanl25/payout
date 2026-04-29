from django.core.management.base import BaseCommand
from django.db import transaction

from apps.ledger.models import LedgerEntry
from apps.ledger.services import record_funding
from apps.merchants.models import BankAccount, Merchant
from apps.payouts.models import Payout
from apps.payouts.services import (
    claim_payout_for_processing,
    create_payout,
    mark_payout_completed,
    mark_payout_failed,
)


class Command(BaseCommand):
    help = "Seeds demo merchants, bank accounts, credit history, and payout states."

    @transaction.atomic
    def handle(self, *args, **options):
        merchants = [
            ("demo-merchant", "Studio Banyan", 500_000),
            ("agency-aurora", "Aurora Growth", 325_000),
            ("freelancer-kabir", "Kabir Design Co", 185_000),
        ]
        created_payouts = 0
        for code, name, opening_credit in merchants:
            merchant, _ = Merchant.objects.get_or_create(
                code=code,
                defaults={"name": name, "metadata": {"segment": "demo"}},
            )
            bank_account, _ = BankAccount.objects.get_or_create(
                merchant=merchant,
                label="Primary INR account",
                defaults={
                    "account_holder_name": name,
                    "account_number_last4": "4242",
                    "ifsc": "PLAY0000001",
                },
            )
            if not LedgerEntry.objects.filter(merchant=merchant).exists():
                record_funding(
                    merchant=merchant,
                    amount_paise=opening_credit,
                    reference=f"{code}-opening-credit",
                    metadata={"source": "seed_demo"},
                )
                record_funding(
                    merchant=merchant,
                    amount_paise=75_000,
                    reference=f"{code}-invoice-1042",
                    metadata={"source": "seed_demo", "invoice": "INV-1042"},
                )

            if code == "demo-merchant" and not Payout.objects.filter(merchant=merchant).exists():
                completed = create_payout(
                    merchant=merchant,
                    idempotency_key="seed-completed",
                    amount_paise=80_000,
                    bank_account_public_id=str(bank_account.public_id),
                    client_reference="seed-completed",
                    metadata={"force_outcome": "success", "seeded": True},
                    enqueue=False,
                ).payout
                claim_payout_for_processing(str(completed.public_id))
                mark_payout_completed(str(completed.public_id))

                failed = create_payout(
                    merchant=merchant,
                    idempotency_key="seed-failed",
                    amount_paise=55_000,
                    bank_account_public_id=str(bank_account.public_id),
                    client_reference="seed-failed",
                    metadata={"force_outcome": "failed", "seeded": True},
                    enqueue=False,
                ).payout
                claim_payout_for_processing(str(failed.public_id))
                mark_payout_failed(
                    str(failed.public_id),
                    reason="Seeded bank failure; funds returned.",
                    code="seed_failure",
                )

                processing = create_payout(
                    merchant=merchant,
                    idempotency_key="seed-processing",
                    amount_paise=25_000,
                    bank_account_public_id=str(bank_account.public_id),
                    client_reference="seed-processing",
                    metadata={"force_outcome": "hang", "seeded": True},
                    enqueue=False,
                ).payout
                claim_payout_for_processing(str(processing.public_id))
                created_payouts += 3

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(merchants)} merchants and {created_payouts} demo payouts. "
                "Use X-Merchant-Id: demo-merchant."
            )
        )
