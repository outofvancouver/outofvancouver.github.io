"""Search Google's Explore page through SerpApi."""

from datetime import date
from urllib.parse import urlencode

from flight_deals.fares import Fare
from flight_deals.web import RequestError, request_json

SEARCH_URL = "https://serpapi.com/search"
ANY_MONTH = 0  # SerpApi's value for "any time in the next 6 months"
ROUND_TRIP = 1
FLIGHTS_ONLY = 1


def months_to_search(today, count):
    """Any month first, then each upcoming month, up to count searches."""
    upcoming = [(today.month - 1 + offset) % 12 + 1 for offset in range(1, count)]
    return [ANY_MONTH, *upcoming]


def search_fares(month, config, api_key, today):
    params = {
        "engine": "google_travel_explore",
        "departure_id": config["origin"],
        "currency": config["currency"],
        "gl": "ca",
        "hl": "en",
        "type": ROUND_TRIP,
        "travel_mode": FLIGHTS_ONLY,
        "month": month,
        "travel_duration": config["travel_duration"],
        "stops": config["stops"],
        "api_key": api_key,
    }
    response = request_json(f"{SEARCH_URL}?{urlencode(params)}")
    _raise_for_error(response)
    fares = (parse_fare(result, today) for result in response.get("destinations", []))
    return [fare for fare in fares if fare]


def _raise_for_error(response):
    """SerpApi reports an empty search as an error, but it isn't a failure."""
    error = response.get("error")
    if error and "any results" not in error:
        raise RequestError(error)


def parse_fare(result, today):
    """Return a Fare, or None if the result lacks an airport, date or price."""
    try:
        airport = result["destination_airport"]["code"]
        return Fare(
            seen_on=today,
            airport=airport,
            city=result.get("name", airport),
            country=result.get("country", ""),
            departs=date.fromisoformat(result["start_date"]),
            returns=_optional_date(result.get("end_date")),
            price=float(result["flight_price"]),
            stops=result.get("number_of_stops"),
            airline=result.get("airline", ""),
        )
    except (KeyError, TypeError, ValueError):
        return None


def _optional_date(text):
    return date.fromisoformat(text) if text else None
