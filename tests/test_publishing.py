from datetime import timedelta

import pytest

from flight_deals.formatting import searchable
from flight_deals.site import build_page
from flight_deals.track import save_fares


def test_page_shows_deals_and_escapes_names(store, make_fare, config, today):
    fare = make_fare(price=600.0, city="<script>alert(1)</script>")
    save_fares([fare], store, config, today)
    page = build_page(store, config, today)
    assert "Under our $650 limit" in page
    assert "<script>alert" not in page


def test_page_builds_before_the_first_check(store, config, today):
    assert "after the first daily check" in build_page(store, config, today)


def test_telegram_button_needs_a_channel(store, config, today):
    assert "t.me" not in build_page(store, config | {"telegram_channel": ""}, today)
    assert "t.me/example" in build_page(store, config | {"telegram_channel": "example"}, today)


def test_fares_are_grouped_in_config_order(store, make_fare, config, today):
    store.add_prices([
        make_fare(airport="CDG", region="Europe", price=500.0),
        make_fare(airport="YYC", region="Western Canada", price=900.0),
        make_fare(airport="YYZ", region="the rest of Canada", price=700.0),
    ], today)
    page = build_page(store, config, today)
    titles = ["Western Canada", "The rest of Canada", "Europe"]
    positions = [page.index(f"<strong>{title}</strong>") for title in titles]
    assert positions == sorted(positions)


def test_nonstop_places_are_matched_by_city(store, make_fare, config, today):
    store.add_prices([make_fare(airport="LGW", stops=1)], today)
    assert "Nonstop available" not in build_page(store, config, today)
    store.replace_nonstops([make_fare(airport="LHR", stops=0)])
    assert "Nonstop available" in build_page(store, config, today)


def test_cities_that_share_a_name_are_not_mixed_up(store, make_fare, config, today):
    portland = {"city": "Portland", "country": "United States", "region": "United States"}
    store.add_prices([
        make_fare(airport="PDX", stops=1, **portland),
        make_fare(airport="PWM", stops=1, **portland),
    ], today)
    store.replace_nonstops([make_fare(airport="PDX", stops=0, **portland)])
    assert build_page(store, config, today).count("Nonstop available") == 1


@pytest.mark.parametrize("price_now, status, is_expired", [
    (600.0, "still $600 in the latest check", False),
    (640.0, "now from $640", False),
    (900.0, "now from $900", True),
])
def test_deals_show_how_the_price_has_moved(
        store, make_fare, config, today, price_now, status, is_expired):
    save_fares([make_fare(price=600.0)], store, config, today)
    tomorrow = today + timedelta(days=1)
    store.add_prices([make_fare(price=price_now, seen_on=tomorrow)], tomorrow)
    page = build_page(store, config, tomorrow)
    assert status in page
    assert (' class="expired"' in page) == is_expired


def test_a_reposted_deal_is_listed_once(store, make_fare, config, today):
    for day in (today, today + timedelta(days=8)):
        save_fares([make_fare(price=600.0, seen_on=day)], store, config, day)
    assert len(store.deals()) == 2
    assert build_page(store, config, today + timedelta(days=8)).count("Under our") == 1


def test_search_text_ignores_accents():
    assert searchable("Cancún, Zürich, Québec") == "cancun, zurich, quebec"
