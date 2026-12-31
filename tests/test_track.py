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
