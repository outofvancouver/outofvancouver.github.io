"""Decide which fares are deals."""

from collections import defaultdict
from dataclasses import asdict
from datetime import timedelta
from statistics import median

from flight_deals.fares import Deal, cheapest_by


def find_deals(fares, history, config):
    """Return deals, best first."""
    usual_prices = _usual_prices(history, config["min_history_days"])
    limits = {region["name"]: region["max_price"] for region in config["regions"]}
    deals = []
    for fare in fares:
        usual_price = usual_prices.get(fare.airport)
        limit = limits.get(fare.region)
        if _is_deal(fare.price, usual_price, limit, config["min_discount"]):
            deals.append(Deal(**asdict(fare), usual_price=usual_price, price_limit=limit))
    return sorted(deals, key=lambda deal: deal.price_ratio)


def without_repeats(deals, published, today, config):
    """Drop deals published lately, unless the price has fallen a lot further."""
    cutoff = today - timedelta(days=config["repeat_days"])
    recent = cheapest_by(
        lambda deal: deal.airport,
        (deal for deal in published if deal.seen_on > cutoff),
    )
    max_ratio = 1 - config["repeat_discount"]
    return [
        deal for deal in deals
        if deal.airport not in recent
        or deal.price <= recent[deal.airport].price * max_ratio
    ]


def _usual_prices(history, min_days):
    """Median daily price per airport, for airports with enough days of history."""
    daily_cheapest = cheapest_by(lambda fare: (fare.airport, fare.seen_on), history)
    prices = defaultdict(list)
    for fare in daily_cheapest.values():
        prices[fare.airport].append(fare.price)
    return {
        airport: median(daily) for airport, daily in prices.items() if len(daily) >= min_days
    }


def _is_deal(price, usual_price, limit, min_discount):
    """Judge by the usual price if it's known, and by the region's limit if not."""
    if usual_price is not None:
        return price <= usual_price * (1 - min_discount)
    return limit is not None and price <= limit
