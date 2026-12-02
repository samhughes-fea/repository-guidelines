from datetime import date

from ledger.accounts import Account
from ledger.misc.csvio import read_statement
from ledger.reconcile import reconcile

STATEMENT = "date,amount,type,description\n2026-01-06,12.50,CR,INV1 payment\n2026-01-09,9.99,DR,bank fee\n"


def test_matches_within_window():
    account = Account("cash")
    account.post(date(2026, 1, 5), "12.50", "INV1")
    match = reconcile(account, read_statement(STATEMENT))
    assert len(match.pairs) == 1
    assert [line.description for line in match.unmatched_lines] == ["bank fee"]
    assert match.total_minor == 1250
