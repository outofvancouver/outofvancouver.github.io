from datetime import date, timedelta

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


@pytest.fixture
def sent_messages(monkeypatch, store, make_fare, config):
    """Run main() without the network, and return a function giving what it posted."""
    def run_on(day):
        sent = []
        monkeypatch.setenv("SERPAPI_KEY", "key")
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")
        monkeypatch.setattr(track, "FareStore", lambda _: store)
        monkeypatch.setattr(track, "local_today", lambda _: day)
        monkeypatch.setattr(track, "search_region", lambda *_: [make_fare(seen_on=day)])
        monkeypatch.setattr(track, "send_message", lambda text, *_: sent.append(text))
        track.main()
        return sent
    return run_on


def test_quiet_days_post_nothing(sent_messages, today):
    assert sent_messages(today) == []


def test_roundup_posts_once_on_sunday(sent_messages):
    sunday = date(2027, 1, 3)
    [message] = sent_messages(sunday)
    assert "This week's cheapest" in message
    assert sent_messages(sunday) == []


def test_backup_runs_do_not_search_again(sent_messages, monkeypatch, today):
    sent_messages(today)
    monkeypatch.setattr(track, "collect_fares", lambda *_: pytest.fail("searched again"))
    monkeypatch.setattr(track.sys, "argv", ["track", "--once-a-day"])
    sent_messages(today)
