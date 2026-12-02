from __future__ import annotations

from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation


def to_minor_units(amount: str) -> int:
    try:
        value = Decimal(amount.replace(",", "").strip())
    except InvalidOperation as exc:
        raise ValueError(f"not an amount: {amount!r}") from exc
    return int((value * 100).quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def from_minor_units(minor: int) -> Decimal:
    return (Decimal(minor) / 100).quantize(Decimal("0.01"))


def round_half_even(value: float, places: int) -> float:
    q = Decimal(1).scaleb(-places)
    return float(Decimal(str(value)).quantize(q, rounding=ROUND_HALF_EVEN))


def format_money(minor: int, currency: str = "GBP") -> str:
    symbol = {"GBP": "£", "EUR": "€", "USD": "$"}.get(currency, currency + " ")
    sign = "-" if minor < 0 else ""
    return f"{sign}{symbol}{abs(from_minor_units(minor)):,.2f}"


def parse_signed(amount: str, debit: bool) -> int:
    minor = to_minor_units(amount)
    return -minor if debit else minor
