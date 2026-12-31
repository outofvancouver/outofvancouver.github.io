from datetime import timedelta

from flight_deals import track
from flight_deals.web import RequestError


def test_one_failed_search_does_not_stop_the_rest(monkeypatch, make_fare, config, today):
    def search(region, *_):
        if region["name"] == "Canada":
            raise RequestError("HTTP 500")
        return [make_fare(region=region["name"])]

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


def test_hawaii_counts_as_the_united_states(make_fare, config):
    hilo = make_fare(region="Oceania", country="United States")
    sydney = make_fare(region="Oceania", country="Australia")
    fares = track.prefer_country_regions([hilo, sydney], config["regions"])
    assert [fare.region for fare in fares] == ["United States", "Oceania"]


def test_two_checks_in_a_day_list_each_airport_once(store, make_fare, today):
    store.add_prices([make_fare(price=700.0)], today)
    store.add_prices([make_fare(price=650.0)], today)
    assert store.latest_prices() == [make_fare(price=650.0)]
