from datetime import timedelta

import pytest

from flight_deals.deals import find_deals, without_repeats


@pytest.fixture
def history(make_fare, today):
    return [make_fare(price=1000.0, seen_on=today - timedelta(days=n)) for n in range(1, 21)]


def test_fare_well_below_the_usual_price_is_a_deal(make_fare, history, config):
    [deal] = find_deals([make_fare(price=690.0)], history, config)
    assert deal.usual_price == 1000.0


def test_history_overrides_the_price_limit(make_fare, history, config):
    usually_700 = [make_fare(price=700.0, seen_on=fare.seen_on) for fare in history]
    assert find_deals([make_fare(price=600.0)], usually_700, config) == []


def test_best_deals_come_first(make_fare, config):
    london = make_fare(price=400.0)
    calgary = make_fare(price=115.0, airport="YYC", region="Western Canada")
    deals = find_deals([calgary, london], [], config)
    assert [deal.airport for deal in deals] == ["LGW", "YYC"]


@pytest.mark.parametrize("price, is_deal", [(650.0, True), (651.0, False)])
def test_price_limit_applies_without_history(make_fare, config, price, is_deal):
    assert bool(find_deals([make_fare(price=price)], [], config)) == is_deal


@pytest.mark.parametrize("price, is_new", [(590.0, False), (500.0, True)])
def test_repeats_need_a_much_lower_price(make_fare, config, today, price, is_new):
    published = find_deals([make_fare(price=600.0)], [], config)
    deals = find_deals([make_fare(price=price)], [], config)
    tomorrow = today + timedelta(days=1)
    assert bool(without_repeats(deals, published, tomorrow, config)) == is_new


def test_deals_can_repeat_after_a_week(make_fare, config, today):
    deals = find_deals([make_fare(price=600.0)], [], config)
    next_week = today + timedelta(days=7)
    assert without_repeats(deals, deals, next_week, config) == deals
