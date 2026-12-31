import pytest

from flight_deals import serpapi, web
from flight_deals.web import RequestError

EUROPE = {"name": "Europe", "area_id": "/m/02j9z"}
RESULT = {
    "name": "London", "country": "United Kingdom", "start_date": "2027-03-03",
    "end_date": "2027-03-10", "destination_airport": {"code": "LGW"},
    "flight_price": 900, "number_of_stops": 0, "airline": "Example Air",
}


def test_parses_a_result(make_fare, today):
    assert serpapi.parse_fare(RESULT, "Europe", today) == make_fare()


@pytest.mark.parametrize("field", ["destination_airport", "start_date", "flight_price"])
def test_skips_results_missing_essentials(today, field):
    assert serpapi.parse_fare({**RESULT, field: None}, "Europe", today) is None


def test_empty_search_is_not_a_failure(monkeypatch, config, today):
    response = {"error": "Google hasn't returned any results for this query."}
    monkeypatch.setattr(serpapi, "request_json", lambda url: response)
    assert serpapi.search_region(EUROPE, config, "key", today) == []


def test_errors_do_not_reveal_the_api_key(monkeypatch, config, today):
    def fail(url, *_, **__):
        raise OSError(f"could not reach {url}")

    monkeypatch.setattr(web.urllib.request, "urlopen", fail)
    with pytest.raises(RequestError) as caught:
        serpapi.search_region(EUROPE, config, "secret-key", today)
    assert "secret-key" not in str(caught.value)
