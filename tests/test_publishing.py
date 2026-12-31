from flight_deals import telegram
from flight_deals.deals import find_deals
from flight_deals.site import build_page
from flight_deals.track import save_fares


def test_telegram_messages_fit_the_limit(make_fare, config):
    deals = find_deals([make_fare(price=600.0)] * 60, [], config)
    messages = telegram.build_messages(deals, config)
    assert sum(message.count("London") for message in messages) == 60
    assert all(len(message) <= telegram.MAX_MESSAGE_LENGTH for message in messages)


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
