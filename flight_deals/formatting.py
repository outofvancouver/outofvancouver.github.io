"""Describe fares in words, for both the website and Telegram."""

import unicodedata
from urllib.parse import urlencode


def format_price(price):
    return f"${price:,.0f}"


def format_date(day):
    return f"{day:%b} {day.day}, {day.year}"


def format_place(fare):
    return _join(", ", fare.city, fare.country)


def format_trip(fare):
    """Dates, airline and any stops. The website shows nonstop flights as a badge."""
    stops = "" if fare.is_nonstop else _format_stops(fare.stops)
    return _join(" · ", _format_dates(fare), fare.airline, stops)


def format_short_trip(fare):
    return _join(
        " · ", _format_short_dates(fare), fare.airline, _format_stops(fare.stops))


def format_reason(deal):
    if deal.usual_price:
        discount = 1 - deal.price / deal.usual_price
        return f"{discount:.0%} below the usual {format_price(deal.usual_price)}"
    return f"Under our {format_price(deal.price_limit)} limit for {deal.region}"


def format_region_title(name):
    return name[:1].upper() + name[1:]


def searchable(text):
    """Lowercase without accents, so that "cancun" finds Cancún."""
    letters = unicodedata.normalize("NFD", text.lower())
    return "".join(letter for letter in letters if not unicodedata.combining(letter))


def google_flights_url(fare, origin):
    query = f"Flights from {origin} to {fare.airport} on {fare.departs}"
    if fare.returns:
        query += f" through {fare.returns}"
    return "https://www.google.com/travel/flights?" + urlencode({"q": query})


def _format_dates(fare):
    if fare.returns:
        return f"{format_date(fare.departs)} to {format_date(fare.returns)}"
    return f"Leaves {format_date(fare.departs)}"


def _format_short_dates(fare):
    """Leave out whatever the two dates share: "Jan 25 – 31" or "Jan 29 – Feb 4"."""
    start, end = fare.departs, fare.returns
    if not end:
        return f"Leaves {start:%b} {start.day}"
    if start.year != end.year:
        return f"{format_date(start)} – {format_date(end)}"
    if start.month != end.month:
        return f"{start:%b} {start.day} – {end:%b} {end.day}"
    return f"{start:%b} {start.day} – {end.day}"


def _format_stops(stops):
    if stops is None:
        return ""
    return {0: "nonstop", 1: "1 stop"}.get(stops, f"{stops} stops")


def _join(separator, *parts):
    return separator.join(part for part in parts if part)
