"""Seed the singleton External system account.

Its UUID is fixed (config.settings.EXTERNAL_ACCOUNT_ID) so all environments
share the same identifier and the API can recognize it without a DB lookup.
"""

import uuid
from django.conf import settings
from django.db import migrations


def seed_external(apps, schema_editor):
    Account = apps.get_model("ledger", "AccountModel")
    Account.objects.update_or_create(
        id=uuid.UUID(settings.EXTERNAL_ACCOUNT_ID),
        defaults={"name": "External"},
    )


def remove_external(apps, schema_editor):
    Account = apps.get_model("ledger", "AccountModel")
    Account.objects.filter(id=uuid.UUID(settings.EXTERNAL_ACCOUNT_ID)).delete()


class Migration(migrations.Migration):
    dependencies = [("ledger", "0001_initial")]
    operations = [migrations.RunPython(seed_external, remove_external)]
