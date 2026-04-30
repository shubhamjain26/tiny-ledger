from __future__ import annotations

from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation
from typing import Final

from ledger_fastapi.errors import InvalidAmountError

QUANTUM: Final = Decimal("0.01")
MAX_AMOUNT: Final = Decimal("1000000000000")


def parse_amount(value: str | Decimal) -> Decimal:
    if isinstance(value, bool) or isinstance(value, float):
        raise InvalidAmountError("Amount must be a string, not float/bool.")
    if isinstance(value, Decimal):
        amount = value
    elif isinstance(value, str):
        try:
            amount = Decimal(value)
        except InvalidOperation as exc:
            raise InvalidAmountError(f"Amount {value!r} is not a valid decimal.") from exc
    else:
        raise InvalidAmountError(f"Amount must be str or Decimal, got {type(value).__name__}.")
    if amount.is_nan() or amount.is_infinite():
        raise InvalidAmountError("Amount must be finite.")
    if amount <= 0:
        raise InvalidAmountError("Amount must be > 0.")
    if amount >= MAX_AMOUNT:
        raise InvalidAmountError(f"Amount must be < {MAX_AMOUNT}.")
    if amount.as_tuple().exponent < -2:
        raise InvalidAmountError("Amount must have at most 2 decimal places.")
    return amount.quantize(QUANTUM, rounding=ROUND_HALF_EVEN)
