from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date

from ..utils import parse_signed


@dataclass(frozen=True)
class StatementLine:
    booked_on: date
    amount_minor: int
    description: str
    currency: str = "GBP"


def read_statement(text: str, currency: str = "GBP") -> list[StatementLine]:
    rows = csv.DictReader(text.splitlines())
    lines = []
    for row in rows:
        debit = row.get("type", "").strip().upper() == "DR"
        lines.append(
            StatementLine(
                date.fromisoformat(row["date"]),
                parse_signed(row["amount"], debit),
                row.get("description", "").strip(),
                row.get("currency", currency) or currency,
            )
        )
    return lines


def skip_pending(lines: list[StatementLine]) -> list[StatementLine]:
    return [line for line in lines if not line.description.startswith("PENDING")]
