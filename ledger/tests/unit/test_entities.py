from datetime import datetime, timezone
from decimal import Decimal

import pytest
import uuid_utils

from ledger.domain.entities import Account, Entry, Side, Transaction
from ledger.domain.errors import InvalidNameError, UnbalancedTransactionError


def _uid():
    return uuid_utils.uuid7()


def _now():
    return datetime.now(timezone.utc)


class TestAccount:
    def test_creates_with_trimmed_name(self):
        a = Account.new(name="  Alice's Checking  ")
        assert a.name == "Alice's Checking"

    def test_rejects_empty_name(self):
        with pytest.raises(InvalidNameError):
            Account.new(name="")

    def test_rejects_whitespace_only_name(self):
        with pytest.raises(InvalidNameError):
            Account.new(name="   ")

    def test_rejects_name_over_100_chars(self):
        with pytest.raises(InvalidNameError):
            Account.new(name="x" * 101)

    def test_preserves_internal_whitespace(self):
        a = Account.new(name="Alice  Smith")
        assert a.name == "Alice  Smith"


class TestTransactionInvariant:
    def test_balanced_two_entry_transaction_is_valid(self):
        tx_id = _uid()
        a, b = _uid(), _uid()
        debit = Entry(id=_uid(), transaction_id=tx_id, account_id=a, side=Side.DEBIT, amount=Decimal("10.00"))
        credit = Entry(id=_uid(), transaction_id=tx_id, account_id=b, side=Side.CREDIT, amount=Decimal("10.00"))
        tx = Transaction(id=tx_id, description="ok", created_at=_now(), entries=(debit, credit))
        tx.assert_balanced()  # does not raise

    def test_unbalanced_amounts_rejected(self):
        tx_id = _uid()
        a, b = _uid(), _uid()
        debit = Entry(id=_uid(), transaction_id=tx_id, account_id=a, side=Side.DEBIT, amount=Decimal("10.00"))
        credit = Entry(id=_uid(), transaction_id=tx_id, account_id=b, side=Side.CREDIT, amount=Decimal("9.99"))
        tx = Transaction(id=tx_id, description="bad", created_at=_now(), entries=(debit, credit))
        with pytest.raises(UnbalancedTransactionError):
            tx.assert_balanced()

    def test_two_debits_rejected(self):
        tx_id = _uid()
        a, b = _uid(), _uid()
        e1 = Entry(id=_uid(), transaction_id=tx_id, account_id=a, side=Side.DEBIT, amount=Decimal("10.00"))
        e2 = Entry(id=_uid(), transaction_id=tx_id, account_id=b, side=Side.DEBIT, amount=Decimal("10.00"))
        tx = Transaction(id=tx_id, description="bad", created_at=_now(), entries=(e1, e2))
        with pytest.raises(UnbalancedTransactionError):
            tx.assert_balanced()

    def test_wrong_entry_count_rejected(self):
        tx_id = _uid()
        a = _uid()
        e = Entry(id=_uid(), transaction_id=tx_id, account_id=a, side=Side.DEBIT, amount=Decimal("10.00"))
        tx = Transaction(id=tx_id, description="bad", created_at=_now(), entries=(e,))
        with pytest.raises(UnbalancedTransactionError):
            tx.assert_balanced()
