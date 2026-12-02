"""Write reconciliation results for the finance team."""

from __future__ import annotations

import csv
import io
import json

from .reconcile import Match, _round_totals
from .utils import format_money


def to_csv(match: Match) -> str:
    """One row per matched pair, then one per unmatched item."""
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["status", "date", "reference", "amount"])
    for entry, line in match.pairs:
        writer.writerow(["matched", entry.posted_on.isoformat(), entry.reference, format_money(entry.amount_minor, entry.currency)])
    for entry in match.unmatched_entries:
        writer.writerow(["ledger-only", entry.posted_on.isoformat(), entry.reference, format_money(entry.amount_minor, entry.currency)])
    for line in match.unmatched_lines:
        writer.writerow(["bank-only", line.booked_on.isoformat(), line.description, format_money(line.amount_minor, line.currency)])
    return out.getvalue()


def to_json(match: Match) -> str:
    """A summary for the dashboard feed."""
    summary = {
        "clean": match.is_clean,
        "matched": len(match.pairs),
        "ledger_only": len(match.unmatched_entries),
        "bank_only": len(match.unmatched_lines),
        "total": format_money(_round_totals(match.total_minor)),
    }
    return json.dumps(summary, sort_keys=True)
