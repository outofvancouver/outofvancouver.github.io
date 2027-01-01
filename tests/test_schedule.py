from datetime import UTC, datetime

import pytest

from flight_deals.schedule import choose_task

EARLIEST_HOUR = 7


def at(*moment):
    return datetime(*moment, tzinfo=UTC)


@pytest.mark.parametrize("now, task", [
    (at(2026, 12, 31, 6, 59), "none"),     # too early
    (at(2026, 12, 31, 7, 0), "daily"),     # no prices from today yet
    (at(2026, 12, 30, 15, 0), "none"),     # today is done
])
def test_daily_check_runs_once_from_the_earliest_hour(store, make_fare, today, now, task):
    store.add_prices([make_fare()], today)
    store.replace_nonstops([make_fare()])
    assert choose_task(store, now, EARLIEST_HOUR) == task


@pytest.mark.parametrize("day", [1, 14, 15])
def test_nonstop_check_waits_for_the_daily_check(store, make_fare, today, day):
    now = at(2027, 1, day, 9, 0)
    store.replace_nonstops([make_fare(seen_on=today)])
    assert choose_task(store, now, EARLIEST_HOUR) == "daily"
    store.add_prices([make_fare(seen_on=now.date())], now.date())
    assert choose_task(store, now, EARLIEST_HOUR) == "nonstop"
    store.replace_nonstops([make_fare(seen_on=now.date())])
    assert choose_task(store, now, EARLIEST_HOUR) == "none"
