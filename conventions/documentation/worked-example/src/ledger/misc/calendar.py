from __future__ import annotations

from datetime import date, timedelta

HOLIDAYS = {date(2026, 12, 25), date(2026, 12, 28), date(2027, 1, 1)}


def is_business_day(day: date) -> bool:
    return day.weekday() < 5 and day not in HOLIDAYS


def next_business_day(day: date) -> date:
    nxt = day + timedelta(days=1)
    while not is_business_day(nxt):
        nxt += timedelta(days=1)
    return nxt


def settlement_date(booked: date, lag_days: int = 2) -> date:
    day = booked
    for _ in range(lag_days):
        day = next_business_day(day)
    return day
