import uuid
from datetime import datetime, timezone
from decimal import Decimal

import pytest
import uuid_utils
from django.conf import settings

from ledger.domain.entities import Account, Entry, Side, Transaction
from ledger.infrastructure.repositories import DjangoAccountRepository, DjangoTransactionRepository


def _v7() -> uuid.UUID:
    return uuid.UUID(str(uuid_utils.uuid7()))


@pytest.fixture
def external_id():
    return uuid.UUID(settings.EXTERNAL_ACCOUNT_ID)


@pytest.mark.django_db
def test_save_and_fetch_account_round_trips():
    repo = DjangoAccountRepository()
    account = Account.new(name="Alice")
    repo.save(account)
    fetched = repo.get(account.id)
    assert fetched is not None
    assert fetched.name == "Alice"
    assert fetched.id == account.id


@pytest.mark.django_db
def test_get_returns_none_for_unknown_account():
    repo = DjangoAccountRepository()
    assert repo.get(uuid.uuid4()) is None


@pytest.mark.django_db
def test_save_and_fetch_balanced_transaction_round_trips(external_id):
    accounts = DjangoAccountRepository()
    transactions = DjangoTransactionRepository()
    user = Account.new(name="Bob")
    accounts.save(user)

    tx_id = _v7()
    tx = Transaction(
        id=tx_id,
        description="seed",
        created_at=datetime.now(timezone.utc),
        entries=(
            Entry(id=_v7(), transaction_id=tx_id, account_id=user.id,
                  side=Side.DEBIT, amount=Decimal("10.00")),
            Entry(id=_v7(), transaction_id=tx_id, account_id=external_id,
                  side=Side.CREDIT, amount=Decimal("10.00")),
        ),
    )
    transactions.save(tx)

    refetched = transactions.get(tx.id)
    assert refetched is not None
    assert len(refetched.entries) == 2
    sides = {e.side for e in refetched.entries}
    assert sides == {Side.DEBIT, Side.CREDIT}
