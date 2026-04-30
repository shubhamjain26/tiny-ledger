from decimal import Decimal

import pytest

from ledger_fastapi.errors import InvalidAmountError
from ledger_fastapi.money import parse_amount


def test_accepts_valid_string():
    assert parse_amount("50.00") == Decimal("50.00")


def test_rejects_zero():
    with pytest.raises(InvalidAmountError):
        parse_amount("0.00")


def test_rejects_negative():
    with pytest.raises(InvalidAmountError):
        parse_amount("-1.00")


def test_rejects_float():
    with pytest.raises(InvalidAmountError):
        parse_amount(1.5)


def test_rejects_excess_precision():
    with pytest.raises(InvalidAmountError):
        parse_amount("1.234")


def test_rejects_nan():
    with pytest.raises(InvalidAmountError):
        parse_amount("NaN")
