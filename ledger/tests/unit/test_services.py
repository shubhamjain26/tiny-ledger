from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

import pytest
import uuid_utils

from ledger.domain.entities import Account, Side
from ledger.domain.errors import (
    AccountNotFoundError,
    InsufficientFundsError,
    InvalidAmountError,
)
from ledger.domain.services import (
    compute_balance,
    list_transactions,
    post_deposit,
    post_withdrawal,
)
from ledger.tests.unit.fakes import InMemoryAccountRepository, InMemoryTransactionRepository


@pytest.fixture
def external_id() -> UUID:
    return UUID("0190000a-0000-7000-8000-000000000000")


@pytest.fixture
def repos(external_id):
    accounts = InMemoryAccountRepository()
    transactions = InMemoryTransactionRepository()
    external = Account(id=external_id, name="External", created_at=datetime.now(timezone.utc))
    accounts.save(external)
    return accounts, transactions, external_id


def _make_account(repos, name="Alice") -> Account:
    accounts, _, _ = repos
    a = Account.new(name=name)
    accounts.save(a)
    return a


class TestPostDeposit:
    def test_creates_balanced_transaction(self, repos):
        accounts, transactions, external_id = repos
        a = _make_account(repos)

        tx = post_deposit(
            accounts=accounts,
            transactions=transactions,
            external_id=external_id,
            account_id=a.id,
            amount=Decimal("50.00"),
            description="Paycheck",
        )

        assert len(tx.entries) == 2
        debit = next(e for e in tx.entries if e.side is Side.DEBIT)
        credit = next(e for e in tx.entries if e.side is Side.CREDIT)
        assert debit.account_id == a.id
        assert credit.account_id == external_id
        assert debit.amount == credit.amount == Decimal("50.00")

    def test_raises_when_account_missing(self, repos):
        accounts, transactions, external_id = repos
        with pytest.raises(AccountNotFoundError):
            post_deposit(
                accounts=accounts,
                transactions=transactions,
                external_id=external_id,
                account_id=UUID(str(uuid_utils.uuid7())),
                amount=Decimal("10.00"),
                description="",
            )

    def test_rejects_invalid_amount(self, repos):
        accounts, transactions, external_id = repos
        a = _make_account(repos)
        with pytest.raises(InvalidAmountError):
            post_deposit(
                accounts=accounts,
                transactions=transactions,
                external_id=external_id,
                account_id=a.id,
                amount=Decimal("0"),
                description="",
            )


class TestPostWithdrawal:
    def test_succeeds_when_funds_available(self, repos):
        accounts, transactions, external_id = repos
        a = _make_account(repos)
        post_deposit(
            accounts=accounts, transactions=transactions, external_id=external_id,
            account_id=a.id, amount=Decimal("100.00"), description="seed",
        )
        tx = post_withdrawal(
            accounts=accounts, transactions=transactions, external_id=external_id,
            account_id=a.id, amount=Decimal("30.00"), description="ATM",
        )

        debit = next(e for e in tx.entries if e.side is Side.DEBIT)
        credit = next(e for e in tx.entries if e.side is Side.CREDIT)
        assert debit.account_id == external_id
        assert credit.account_id == a.id

    def test_rejects_when_overdrafts(self, repos):
        accounts, transactions, external_id = repos
        a = _make_account(repos)
        with pytest.raises(InsufficientFundsError):
            post_withdrawal(
                accounts=accounts, transactions=transactions, external_id=external_id,
                account_id=a.id, amount=Decimal("0.01"), description="",
            )

    def test_rejects_at_balance_boundary(self, repos):
        # Withdrawing exactly the balance should succeed; overdraft test above
        # already covers strict-greater. This test pins the boundary.
        accounts, transactions, external_id = repos
        a = _make_account(repos)
        post_deposit(
            accounts=accounts, transactions=transactions, external_id=external_id,
            account_id=a.id, amount=Decimal("10.00"), description="",
        )
        post_withdrawal(
            accounts=accounts, transactions=transactions, external_id=external_id,
            account_id=a.id, amount=Decimal("10.00"), description="",
        )
        assert compute_balance(transactions, a.id) == Decimal("0.00")


class TestComputeBalance:
    def test_zero_when_no_entries(self, repos):
        accounts, transactions, _ = repos
        a = _make_account(repos)
        assert compute_balance(transactions, a.id) == Decimal("0.00")

    def test_sums_debits_minus_credits(self, repos):
        accounts, transactions, external_id = repos
        a = _make_account(repos)
        post_deposit(
            accounts=accounts, transactions=transactions, external_id=external_id,
            account_id=a.id, amount=Decimal("100.00"), description="",
        )
        post_withdrawal(
            accounts=accounts, transactions=transactions, external_id=external_id,
            account_id=a.id, amount=Decimal("40.50"), description="",
        )
        assert compute_balance(transactions, a.id) == Decimal("59.50")


class TestListTransactions:
    def test_returns_in_reverse_chronological_order(self, repos):
        accounts, transactions, external_id = repos
        a = _make_account(repos)
        for amount in ["1.00", "2.00", "3.00"]:
            post_deposit(
                accounts=accounts, transactions=transactions, external_id=external_id,
                account_id=a.id, amount=Decimal(amount), description=amount,
            )
        items = list_transactions(transactions, a.id, limit=10, before_id=None)
        assert [tx.description for tx in items] == ["3.00", "2.00", "1.00"]

    def test_paginates_via_before_id(self, repos):
        accounts, transactions, external_id = repos
        a = _make_account(repos)
        ids = []
        for amount in ["1.00", "2.00", "3.00", "4.00"]:
            tx = post_deposit(
                accounts=accounts, transactions=transactions, external_id=external_id,
                account_id=a.id, amount=Decimal(amount), description=amount,
            )
            ids.append(tx.id)

        page1 = list_transactions(transactions, a.id, limit=2, before_id=None)
        page2 = list_transactions(transactions, a.id, limit=2, before_id=page1[-1].id)
        assert [tx.description for tx in page1] == ["4.00", "3.00"]
        assert [tx.description for tx in page2] == ["2.00", "1.00"]
