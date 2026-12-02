"""Accounts and the entries posted to them."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from .utils import round_half_even, to_minor_units


@dataclass(frozen=True)
class Entry:
    """One posting: an amount in minor units on a date, with a reference."""

    posted_on: date
    amount_minor: int
    reference: str
    currency: str = "GBP"


@dataclass
class Account:
    """A named ledger account holding entries in one currency."""

    name: str
    currency: str = "GBP"
    entries: list[Entry] = field(default_factory=list)

    def post(self, posted_on: date, amount: str, reference: str) -> Entry:
        """Record an amount given as text, for example "12.50"."""
        entry = Entry(posted_on, to_minor_units(amount), reference, self.currency)
        self.entries.append(entry)
        return entry

    def balance_minor(self, until: date | None = None) -> int:
        return sum(e.amount_minor for e in self.entries if until is None or e.posted_on <= until)

    def balance(self, until: date | None = None) -> float:
        return round_half_even(self.balance_minor(until) / 100, 2)

    def entries_between(self, start: date, end: date) -> list[Entry]:
        return [e for e in self.entries if start <= e.posted_on <= end]

    def unmatched(self, matched_refs: set[str]) -> list[Entry]:
        return [e for e in self.entries if e.reference not in matched_refs]
