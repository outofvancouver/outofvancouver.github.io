from datetime import timedelta

import pytest

from flight_deals import track
from flight_deals.web import RequestError


def test_one_failed_search_does_not_stop_the_rest(monkeypatch, make_fare, config, today):
    def search(region, *_):
        if region["name"] == "the rest of Canada":
            raise RequestError("HTTP 500")
        return [make_fare(region=region["name"], country="")]

    monkeypatch.setattr(track, "search_region", search)
    [fare] = track.collect_fares(config, "key", today)
    assert fare.region == "United States"


def test_saved_fares_and_deals_can_be_read_back(store, make_fare, config, today):
    fares = [make_fare(price=600.0), make_fare(airport="CDG", returns=None, stops=None)]
    deals = track.save_fares(fares, store, config, today)
    assert store.latest_prices() == fares
    assert store.deals() == deals and len(deals) == 1
    assert store.prices_before(today, days=90) == []
    assert store.prices_before(today + timedelta(days=1), days=90) == fares


@pytest.mark.parametrize("airport, country, region", [
    ("YYC", "Canada", "Western Canada"),
    ("YYZ", "Canada", "the rest of Canada"),
    ("ITO", "United States", "United States"),
    ("SYD", "Australia", "Oceania"),
])
def test_fares_move_to_their_home_region(make_fare, config, airport, country, region):
    found = make_fare(region="Oceania", airport=airport, country=country)
    [fare] = track.assign_regions([found], config["regions"])
    assert fare.region == region


def test_two_checks_in_a_day_list_each_airport_once(store, make_fare, today):
    store.add_prices([make_fare(price=700.0)], today)
    store.add_prices([make_fare(price=650.0)], today)
    assert store.latest_prices() == [make_fare(price=650.0)]
