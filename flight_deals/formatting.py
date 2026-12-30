"""Describe fares in words, for both the website and Telegram."""

from urllib.parse import urlencode


def format_price(price):
    return f"${price:,.0f}"


def format_date(day):
    return f"{day:%b} {day.day}, {day.year}"


def format_place(fare):
    return _join(", ", fare.city, fare.country)


def format_trip(fare):
    return _join(" · ", _format_dates(fare), fare.airline, _format_stops(fare.stops))


def google_flights_url(fare, origin):
    query = f"Flights from {origin} to {fare.airport} on {fare.departs}"
    if fare.returns:
        query += f" through {fare.returns}"
    return "https://www.google.com/travel/flights?" + urlencode({"q": query})


def _format_dates(fare):
    if fare.returns:
        return f"{format_date(fare.departs)} to {format_date(fare.returns)}"
    return f"Leaves {format_date(fare.departs)}"


def _format_stops(stops):
    if stops is None:
        return ""
    return {0: "nonstop", 1: "1 stop"}.get(stops, f"{stops} stops")


def _join(separator, *parts):
    return separator.join(part for part in parts if part)
