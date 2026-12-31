from datetime import date

import pytest

from flight_deals.deals import find_deals
from flight_deals.flags import flag
from flight_deals.formatting import format_short_trip
from flight_deals.telegram import MAX_DEALS_PER_POST, deals_message, roundup_message


def test_deal_shows_the_discount_only_with_history(make_fare, config, today):
    fare = make_fare(price=600.0)
    history = [make_fare(price=1000.0, seen_on=date(2026, 12, day)) for day in range(1, 21)]
    assert "limit" not in deals_message(find_deals([fare], [], config), config)
    assert "40% below the usual $1,000" in deals_message(
        find_deals([fare], history, config), config)


def test_long_posts_link_to_the_rest(make_fare, config):
    deals = find_deals([make_fare(price=600.0)] * 25, [], config)
    message = deals_message(deals, config)
    assert message.count("See flights") == MAX_DEALS_PER_POST
    assert "25 new deals" in message and "See 15 more" in message


def test_names_are_escaped(make_fare, config):
    deals = find_deals([make_fare(price=600.0, city="A & <B>")], [], config)
    assert "A &amp; &lt;B&gt;, $600" in deals_message(deals, config)


def test_roundup_lists_the_cheapest_fare_per_region(make_fare, config):
    message = roundup_message([
        make_fare(price=900.0),
        make_fare(price=700.0, city="Paris"),
        make_fare(price=300.0, city="Toronto", region="the rest of Canada"),
    ], config)
    assert "London" not in message
    assert message.index("The rest of Canada:") < message.index("Europe:")


@pytest.mark.parametrize("departs, returns, dates", [
    (date(2027, 1, 25), date(2027, 1, 31), "Jan 25 – 31"),
    (date(2027, 1, 29), date(2027, 2, 4), "Jan 29 – Feb 4"),
    (date(2026, 12, 28), date(2027, 1, 3), "Dec 28, 2026 – Jan 3, 2027"),
    (date(2027, 1, 25), None, "Leaves Jan 25"),
])
def test_short_dates(make_fare, departs, returns, dates):
    trip = format_short_trip(make_fare(departs=departs, returns=returns))
    assert trip == f"{dates} · Example Air · nonstop"


@pytest.mark.parametrize("country, expected", [("France", "🇫🇷"), ("Atlantis", "")])
def test_flags(country, expected):
    assert flag(country) == expected
