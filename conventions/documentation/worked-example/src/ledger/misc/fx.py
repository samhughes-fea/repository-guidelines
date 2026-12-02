from __future__ import annotations

from datetime import date

RATES_TO_GBP = {"GBP": 1.0, "EUR": 0.86, "USD": 0.79}


def rate(currency: str, on: date) -> float:
    try:
        return RATES_TO_GBP[currency]
    except KeyError as exc:
        raise ValueError(f"no rate for {currency} on {on}") from exc


def convert_minor(minor: int, source: str, target: str, on: date) -> int:
    if source == target:
        return minor
    in_gbp = minor * rate(source, on)
    return int(round(in_gbp / rate(target, on)))
