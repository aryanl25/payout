from django.contrib import admin

from apps.payouts.models import IdempotencyRecord, Payout

@admin.register(Payout)
class PayoutAdmin(admin.ModelAdmin):
    list_display = ("public_id", "merchant", "amount_paise", "status", "attempt_count", "created_at")
    list_filter = ("status",)
    search_fields = ("public_id", "merchant__code", "client_reference", "idempotency_key")


@admin.register(IdempotencyRecord)
class IdempotencyRecordAdmin(admin.ModelAdmin):
    list_display = ("merchant", "key", "status_code", "payout", "expires_at")
    search_fields = ("merchant__code", "key")
