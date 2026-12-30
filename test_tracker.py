import tomllib
from datetime import date, timedelta
from xml.etree import ElementTree

import build_site
import tracker

TODAY = date(2026, 12, 30)
CONFIG = tomllib.loads((tracker.ROOT / "config.toml").read_text(encoding="utf-8"))


def item(price, code="LGW", country="United Kingdom", start="2027-03-03"):
    return {
        "name": "London", "country": country, "start_date": start,
        "destination_airport": {"code": code}, "flight_price": price,
        "flight_duration": 560, "number_of_stops": 0, "airline": "Example Air",
    }


def seed(data_dir, price, days):
    for n in range(1, days + 1):
        day = TODAY - timedelta(days=n)
        row = tracker.parse_destination(item(price), day)
        tracker.append_csv(data_dir / f"prices-{day:%Y-%m}.csv", tracker.PRICE_FIELDS, [row])


def scan(data_dir, price, today=TODAY):
    posted = []
    code = tracker.run(CONFIG, data_dir, today, "key", fetch=lambda *_: [item(price)],
                       post=lambda deals, _: posted.extend(deals) or True)
    return code, posted


def test_months_wrap_around_the_year():
    assert tracker.months_to_scan(TODAY, 6) == [0, 1, 2, 3, 4, 5]
    assert tracker.months_to_scan(date(2026, 9, 1), 6) == [0, 10, 11, 12, 1, 2]


def test_results_without_a_fare_are_skipped():
    assert tracker.parse_destination({"name": "Nowhere"}, TODAY) is None
    assert tracker.parse_destination(item(None), TODAY) is None


def test_alerts_when_well_below_the_median(tmp_path):
    seed(tmp_path, 1000, 20)
    code, sent = scan(tmp_path, 690)
    assert code == 0 and len(sent) == 1
    assert "31% below the usual $1,000" in sent[0]["reason"]


def test_no_alert_for_a_small_drop_even_under_the_limit(tmp_path):
    seed(tmp_path, 700, 20)
    assert scan(tmp_path, 600)[1] == []


def test_price_limits_apply_until_there_is_history(tmp_path):
    assert len(scan(tmp_path / "a", 640)[1]) == 1
    assert scan(tmp_path / "b", 660)[1] == []


def test_deals_are_not_repeated_unless_much_cheaper(tmp_path):
    assert len(scan(tmp_path, 600)[1]) == 1
    tomorrow = TODAY + timedelta(days=1)
    assert scan(tmp_path, 590, tomorrow)[1] == []
    assert len(scan(tmp_path, 500, tomorrow)[1]) == 1


def test_fails_when_every_search_fails(tmp_path):
    def broken(*_):
        raise tracker.FetchError("HTTP 401: Invalid API key")

    assert tracker.run(CONFIG, tmp_path, TODAY, "key", fetch=broken) == 1
    assert list(tmp_path.iterdir()) == []


def test_network_errors_do_not_leak_the_api_key(monkeypatch):
    def broken(url, timeout):
        raise OSError(f"could not reach {url}")

    monkeypatch.setattr(tracker.urllib.request, "urlopen", broken)
    try:
        tracker.fetch_month(0, CONFIG, "secret-key")
    except tracker.FetchError as err:
        assert "secret-key" not in str(err)
    else:
        raise AssertionError("expected FetchError")


def test_telegram_messages_stay_under_the_limit():
    deal = tracker.parse_destination(item(500), TODAY) | {"reason": "cheap"}
    messages = tracker.telegram_messages([deal] * 60, CONFIG)
    assert len(messages) > 1 and all(len(m) <= 4000 for m in messages)


def test_site_shows_deals_and_escapes_names(tmp_path):
    bad = item(500) | {"name": "<script>alert(1)</script> & Co"}
    tracker.run(CONFIG, tmp_path / "data", TODAY, "key", fetch=lambda *_: [bad],
                post=lambda *_: True)
    out = tmp_path / "site"
    build_site.build(CONFIG, tmp_path / "data", out, TODAY, "https://me.github.io/x/")
    page = (out / "index.html").read_text()
    assert "$500" in page and "<script>alert" not in page and "{{" not in page
    feed = ElementTree.parse(out / "feed.xml")
    assert len(feed.findall("./channel/item")) == 1


def test_site_builds_before_the_first_check(tmp_path):
    build_site.build(CONFIG, tmp_path / "data", tmp_path / "site", TODAY, "https://me.github.io/x/")
    assert "first check" in (tmp_path / "site" / "index.html").read_text()
