"""Match ledger entries to bank statement lines."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from .accounts import Account, Entry
from .misc.csvio import StatementLine
from .misc.fx import convert_minor


@dataclass
class Match:
    """The outcome of one reconciliation run."""

    pairs: list[tuple[Entry, StatementLine]]
    unmatched_entries: list[Entry]
    unmatched_lines: list[StatementLine]
    total_minor: int

    @property
    def is_clean(self) -> bool:
        return not self.unmatched_entries and not self.unmatched_lines


def reconcile(account: Account, lines: list[StatementLine], window_days: int = 3, for_export: bool = False) -> Match:
    """Pair each entry with a statement line of the same amount within a date window.

    When ``for_export`` is set, totals are rounded to whole units and lines in a
    foreign currency are converted, because the export format wants that.
    """
    pairs: list[tuple[Entry, StatementLine]] = []
    remaining = list(lines)
    for entry in sorted(account.entries, key=lambda e: e.posted_on):
        line = _best_line(entry, remaining, window_days, account.currency)
        if line is not None:
            pairs.append((entry, line))
            remaining.remove(line)
    matched = {e.reference for e, _ in pairs}
    total = sum(e.amount_minor for e, _ in pairs)
    if for_export:
        total = _round_totals(total)
        remaining = [_to_currency(line, account.currency) for line in remaining]
    return Match(pairs, account.unmatched(matched), remaining, total)


def _best_line(entry: Entry, lines: list[StatementLine], window_days: int, currency: str) -> StatementLine | None:
    window = timedelta(days=window_days)
    candidates = [
        line
        for line in lines
        if abs(line.booked_on - entry.posted_on) <= window and _amount_in(line, currency) == entry.amount_minor
    ]
    if not candidates:
        return None
    return min(candidates, key=lambda line: abs(line.booked_on - entry.posted_on))


def _amount_in(line: StatementLine, currency: str) -> int:
    if line.currency == currency:
        return line.amount_minor
    return convert_minor(line.amount_minor, line.currency, currency, line.booked_on)


def _to_currency(line: StatementLine, currency: str) -> StatementLine:
    if line.currency == currency:
        return line
    return StatementLine(line.booked_on, _amount_in(line, currency), line.description, currency)


def _round_totals(total_minor: int) -> int:
    return int(round(total_minor / 100.0)) * 100
