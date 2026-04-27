"""Django ORM models. Mirror the domain entities.

Immutability is enforced by overriding `save()` to reject updates after the
initial insert. This is belt-and-braces — there is no API path that calls
update — but it makes accidental misuse loud rather than silent.
"""

from __future__ import annotations

import uuid

import uuid_utils
from django.db import models

from ledger.domain.errors import (
    AccountImmutableError,
    EntryImmutableError,
    IdempotencyRecordImmutableError,
    TransactionImmutableError,
)


def _new_uuid7() -> uuid.UUID:
    return uuid.UUID(str(uuid_utils.uuid7()))


class _ImmutableModel(models.Model):
    """Base for append-only models.

    Uses Django's canonical `_state.adding` flag — True only on the first
    successful INSERT. Any subsequent `.save()` (an UPDATE in SQL terms)
    raises. This is cheaper than checking `.exists()` and matches Django's
    idiomatic pattern.
    """

    class Meta:
        abstract = True

    immutable_error: type[Exception] = Exception  # overridden by subclass

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise self.immutable_error(f"{type(self).__name__} {self.pk} is immutable; updates are not permitted.")
        super().save(*args, **kwargs)


class AccountModel(_ImmutableModel):
    id = models.UUIDField(primary_key=True, default=_new_uuid7, editable=False)
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    immutable_error = AccountImmutableError

    class Meta:
        db_table = "ledger_account"
        ordering = ["-id"]


class TransactionModel(_ImmutableModel):
    id = models.UUIDField(primary_key=True, default=_new_uuid7, editable=False)
    description = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    immutable_error = TransactionImmutableError

    class Meta:
        db_table = "ledger_transaction"
        ordering = ["-id"]


class EntryModel(_ImmutableModel):
    DEBIT = "DEBIT"
    CREDIT = "CREDIT"
    SIDES = [(DEBIT, DEBIT), (CREDIT, CREDIT)]

    id = models.UUIDField(primary_key=True, default=_new_uuid7, editable=False)
    transaction = models.ForeignKey(
        TransactionModel, on_delete=models.PROTECT, related_name="entries"
    )
    account = models.ForeignKey(
        AccountModel, on_delete=models.PROTECT, related_name="entries"
    )
    side = models.CharField(max_length=6, choices=SIDES)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    immutable_error = EntryImmutableError

    class Meta:
        db_table = "ledger_entry"
        indexes = [
            models.Index(fields=["account", "-created_at"], name="entry_account_created_idx"),
        ]


class IdempotencyRecord(_ImmutableModel):
    """Write-once store for idempotency key → response mapping.

    Created inside transaction.atomic() alongside the service call so that
    both succeed or both roll back. Records are never updated; cleanup of
    expired records (> 24h) is a background concern not implemented here.
    Deletion (for TTL cleanup) is safe because _ImmutableModel only blocks
    .save() on existing records, not .delete().
    """

    immutable_error = IdempotencyRecordImmutableError

    key = models.CharField(max_length=255, unique=True)
    request_hash = models.CharField(max_length=64)
    status_code = models.IntegerField()
    response_json = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "ledger"
        db_table = "ledger_idempotency_record"
