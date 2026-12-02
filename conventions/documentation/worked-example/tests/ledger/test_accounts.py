from datetime import date

from ledger.accounts import Account


def test_post_and_balance():
    account = Account("cash")
    account.post(date(2026, 1, 5), "12.50", "INV1")
    account.post(date(2026, 1, 6), "-2.25", "REF1")
    assert account.balance_minor() == 1025
    assert account.balance(until=date(2026, 1, 5)) == 12.5
