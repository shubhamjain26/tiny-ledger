from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

import pytest
import uuid_utils

from ledger_fastapi.constants import EXTERNAL_ACCOUNT_ID
from ledger_fastapi.errors import AccountNotFoundError, InsufficientFundsError
from ledger_fastapi.services import compute_balance, post_deposit, post_withdrawal
from ledger_fastapi.store import AccountRecord, Store


@pytest.fixture
def store():
    s = Store()
    account_id = UUID(str(uuid_utils.uuid7()))
    s.accounts[account_id] = AccountRecord(
        id=account_id, name="Alice", created_at=datetime.now(timezone.utc)
    )
    return s, account_id


def test_deposit_creates_balanced_entries(store):
    s, account_id = store
    tx = post_deposit(store=s, account_id=account_id, amount=Decimal("50.00"), description="pay")
    assert len(tx.entries) == 2
    sides = {e.side: e for e in tx.entries}
    assert sides["DEBIT"].account_id == account_id
    assert sides["CREDIT"].account_id == EXTERNAL_ACCOUNT_ID
    assert sides["DEBIT"].amount == sides["CREDIT"].amount == Decimal("50.00")


def test_deposit_increases_balance(store):
    s, account_id = store
    post_deposit(store=s, account_id=account_id, amount=Decimal("75.00"), description="")
    assert compute_balance(store=s, account_id=account_id) == Decimal("75.00")


def test_deposit_to_unknown_account_raises(store):
    s, _ = store
    with pytest.raises(AccountNotFoundError):
        post_deposit(store=s, account_id=UUID(str(uuid_utils.uuid7())), amount=Decimal("10.00"), description="")


def test_withdrawal_decreases_balance(store):
    s, account_id = store
    post_deposit(store=s, account_id=account_id, amount=Decimal("100.00"), description="")
    post_withdrawal(store=s, account_id=account_id, amount=Decimal("30.00"), description="")
    assert compute_balance(store=s, account_id=account_id) == Decimal("70.00")


def test_withdrawal_exceeding_balance_raises(store):
    s, account_id = store
    post_deposit(store=s, account_id=account_id, amount=Decimal("50.00"), description="")
    with pytest.raises(InsufficientFundsError):
        post_withdrawal(store=s, account_id=account_id, amount=Decimal("999.00"), description="")


def test_withdrawal_at_exact_balance_succeeds(store):
    s, account_id = store
    post_deposit(store=s, account_id=account_id, amount=Decimal("100.00"), description="")
    post_withdrawal(store=s, account_id=account_id, amount=Decimal("100.00"), description="")
    assert compute_balance(store=s, account_id=account_id) == Decimal("0.00")
