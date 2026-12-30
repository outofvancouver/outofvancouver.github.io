from datetime import timedelta

from flight_deals import track
from flight_deals.web import RequestError


def test_one_failed_search_does_not_stop_the_rest(monkeypatch, make_fare, config, today):
    def search(month, *_):
        if month == 0:
            raise RequestError("HTTP 500")
        return [make_fare(price=900.0 - month)]

    monkeypatch.setattr(track, "search_fares", search)
    [fare] = track.collect_fares(config, "key", today)
    assert fare.price == 895.0


def test_saved_fares_and_deals_can_be_read_back(store, make_fare, config, today):
    fares = [make_fare(price=600.0), make_fare(airport="CDG", returns=None, stops=None)]
    deals = track.save_fares(fares, store, config, today)
    assert store.latest_prices() == fares
    assert store.deals() == deals and len(deals) == 1
    assert store.prices_before(today, days=90) == []
    assert store.prices_before(today + timedelta(days=1), days=90) == fares
