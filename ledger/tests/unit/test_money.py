from decimal import Decimal

import pytest

from ledger.domain.errors import InvalidAmountError
from ledger.domain.money import MAX_AMOUNT, parse_amount


class TestParseAmount:
    def test_accepts_positive_two_decimal_string(self):
        assert parse_amount("10.00") == Decimal("10.00")

    def test_accepts_positive_two_decimal_decimal(self):
        assert parse_amount(Decimal("10.50")) == Decimal("10.50")

    def test_normalizes_one_decimal_to_two(self):
        # "10.5" is a valid amount; we normalize the scale, not reject the input.
        assert parse_amount("10.5") == Decimal("10.50")

    def test_rejects_zero(self):
        with pytest.raises(InvalidAmountError):
            parse_amount("0.00")

    def test_rejects_negative(self):
        with pytest.raises(InvalidAmountError):
            parse_amount("-1.00")

    def test_rejects_more_than_two_decimals(self):
        with pytest.raises(InvalidAmountError):
            parse_amount("1.234")

    def test_rejects_at_or_above_upper_bound(self):
        with pytest.raises(InvalidAmountError):
            parse_amount(MAX_AMOUNT)
        with pytest.raises(InvalidAmountError):
            parse_amount(MAX_AMOUNT + Decimal("0.01"))

    def test_accepts_just_under_upper_bound(self):
        assert parse_amount(MAX_AMOUNT - Decimal("0.01")) == MAX_AMOUNT - Decimal("0.01")

    def test_rejects_non_numeric_string(self):
        with pytest.raises(InvalidAmountError):
            parse_amount("not-a-number")

    def test_rejects_float_input_type(self):
        # Floats are forbidden across the boundary; reject explicitly to prevent silent loss of precision.
        with pytest.raises(InvalidAmountError):
            parse_amount(1.50)  # type: ignore[arg-type]
