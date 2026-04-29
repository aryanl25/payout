from django.contrib import admin

from apps.ledger.models import LedgerEntry

@admin.register(LedgerEntry)
class LedgerEntryAdmin(admin.ModelAdmin):
    list_display = (
        "merchant",
        "entry_type",
        "amount_paise",
        "available_delta_paise",
        "held_delta_paise",
        "created_at",
    )
    list_filter = ("entry_type",)
    search_fields = ("merchant__code", "reference", "description")
