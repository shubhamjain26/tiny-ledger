from django.apps import AppConfig


class LedgerConfig(AppConfig):
    """Single Django app for the ledger.

    `name` points to the package that holds the ORM models (Django uses this to
    auto-discover `models.py`, `migrations/`, etc.). `label = "ledger"` keeps
    the app label and table-prefix stable so migrations, `apps.get_model`, and
    table names all read as `ledger.*` rather than `infrastructure.*`.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "ledger.infrastructure"
    label = "ledger"
