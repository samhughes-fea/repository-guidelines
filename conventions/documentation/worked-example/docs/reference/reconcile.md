# Reconcile

`reconcile` pairs each ledger entry with a bank statement line of the same amount
booked within `window_days` of it, and returns a `Match`.

`Match.is_clean` is true when nothing is left unmatched on either side.
