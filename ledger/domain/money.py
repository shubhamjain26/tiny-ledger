"""Money primitives for the domain layer.

Single-currency; amounts are bare Decimals with no currency field.
Transport types: `Decimal` and `str`. Float is explicitly rejected at parse
boundaries to prevent silent precision loss.

Rounding policy: ROUND_HALF_EVEN (banker's rounding), the financial-industry default.
"""

from __future__ import annotations

from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation
from typing import Final

from ledger.domain.errors import InvalidAmountError

QUANTUM: Final = Decimal("0.01")
MAX_AMOUNT: Final = Decimal("1000000000000")  # 10^12


def parse_amount(value: str | Decimal) -> Decimal:
    """Validate and normalize a deposit/withdrawal amount.

    Returns a `Decimal` quantized to two decimal places. Raises
    `InvalidAmountError` on any rule violation.
    """
    if isinstance(value, bool) or isinstance(value, float):
        # bool is a subclass of int; reject explicitly. Floats are always rejected.
        raise InvalidAmountError("Amount must be a Decimal or string, not float/bool.")
    if isinstance(value, Decimal):
        amount = value
    elif isinstance(value, str):
        try:
            amount = Decimal(value)
        except InvalidOperation as exc:
            raise InvalidAmountError(f"Amount {value!r} is not a valid decimal.") from exc
    else:
        raise InvalidAmountError(f"Amount must be Decimal or str, got {type(value).__name__}.")

    if amount.is_nan() or amount.is_infinite():
        raise InvalidAmountError("Amount must be finite.")

    if amount <= 0:
        raise InvalidAmountError("Amount must be > 0.")

    if amount >= MAX_AMOUNT:
        raise InvalidAmountError(f"Amount must be < {MAX_AMOUNT}.")

    # Reject more than 2 decimal places. We compare the original scale rather
    # than silently rounding so the API rejects "1.234" instead of accepting
    # it as "1.23".
    if amount.as_tuple().exponent < -2:
        raise InvalidAmountError("Amount must have at most 2 decimal places.")

    return amount.quantize(QUANTUM, rounding=ROUND_HALF_EVEN)


