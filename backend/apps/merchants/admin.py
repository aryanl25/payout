from django.contrib import admin

from apps.merchants.models import BankAccount, Merchant

admin.site.register(Merchant)
admin.site.register(BankAccount)
