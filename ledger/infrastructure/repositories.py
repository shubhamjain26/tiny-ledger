"""Django-backed implementations of the domain repository Protocols.

Translation between ORM rows and domain entities is one-way per call and
allocates fresh dataclasses; we deliberately do not return ORM model instances
through the Protocol surface so domain code stays Django-agnostic.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Iterator
from uuid import UUID

from django.db.models import Case, DecimalField, F, Sum, Value, When

from ledger.domain.entities import Account, Entry, Side, Transaction
from ledger.infrastructure.models import AccountModel, EntryModel, TransactionModel


def _account_from_model(m: AccountModel) -> Account:
    return Account(id=m.id, name=m.name, created_at=m.created_at)


def _entry_from_model(m: EntryModel) -> Entry:
    return Entry(
        id=m.id,
        transaction_id=m.transaction_id,
        account_id=m.account_id,
        side=Side(m.side),
        amount=m.amount,
    )


def _transaction_from_model(m: TransactionModel) -> Transaction:
    entries = tuple(_entry_from_model(e) for e in m.entries.all())
    return Transaction(id=m.id, description=m.description, created_at=m.created_at, entries=entries)


class DjangoAccountRepository:
    def get(self, account_id: UUID) -> Account | None:
        try:
            return _account_from_model(AccountModel.objects.get(pk=account_id))
        except AccountModel.DoesNotExist:
            return None

    def save(self, account: Account) -> None:
        AccountModel.objects.create(id=account.id, name=account.name)

    def list_excluding(
        self, exclude_ids: set[UUID], *, limit: int, before_id: UUID | None
    ) -> list[Account]:
        qs = AccountModel.objects.exclude(id__in=exclude_ids).order_by("-id")
        if before_id is not None:
            qs = qs.filter(id__lt=before_id)
        return [_account_from_model(m) for m in qs[:limit]]


class DjangoTransactionRepository:
    def save(self, transaction: Transaction) -> None:
        tx_row = TransactionModel.objects.create(
            id=transaction.id, description=transaction.description
        )
        EntryModel.objects.bulk_create(
            [
                EntryModel(
                    id=e.id,
                    transaction=tx_row,
                    account_id=e.account_id,
                    side=e.side.value,
                    amount=e.amount,
                )
                for e in transaction.entries
            ]
        )

    def get(self, transaction_id: UUID) -> Transaction | None:
        try:
            m = TransactionModel.objects.prefetch_related("entries").get(pk=transaction_id)
        except TransactionModel.DoesNotExist:
            return None
        return _transaction_from_model(m)

    def entries_for_account(self, account_id: UUID) -> Iterator[Entry]:
        for m in EntryModel.objects.filter(account_id=account_id).iterator():
            yield _entry_from_model(m)

    def balance_for_account(self, account_id: UUID) -> Decimal:
        result = EntryModel.objects.filter(account_id=account_id).aggregate(
            balance=Sum(
                Case(
                    When(side="DEBIT", then=F("amount")),
                    default=Value(Decimal("0")) - F("amount"),
                    output_field=DecimalField(max_digits=20, decimal_places=2),
                )
            )
        )
        return result["balance"] or Decimal("0.00")

    def transactions_for_account(
        self, account_id: UUID, *, limit: int, before_id: UUID | None
    ) -> list[Transaction]:
        # Find transactions that have at least one entry against this account,
        # newest first, with optional cursor.
        tx_ids_qs = (
            EntryModel.objects.filter(account_id=account_id)
            .values_list("transaction_id", flat=True)
            .distinct()
        )
        qs = TransactionModel.objects.filter(id__in=tx_ids_qs).order_by("-id")
        if before_id is not None:
            qs = qs.filter(id__lt=before_id)
        rows = list(qs.prefetch_related("entries")[:limit])
        return [_transaction_from_model(r) for r in rows]
