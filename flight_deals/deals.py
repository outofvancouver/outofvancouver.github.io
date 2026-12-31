"""Decide which fares are deals."""

from collections import defaultdict
from dataclasses import asdict
from datetime import timedelta
from statistics import median

from flight_deals.fares import Deal, cheapest_by


def find_deals(fares, history, config):
    """Return deals, cheapest first."""
    usual_prices = _usual_prices(history, config["min_history_days"])
    limits = {region["name"]: region["max_price"] for region in config["regions"]}
    deals = []
    for fare in fares:
        reason = _deal_reason(fare, usual_prices.get(fare.airport), limits, config)
        if reason:
            deals.append(Deal(**asdict(fare), reason=reason))
    return sorted(deals, key=lambda deal: deal.price)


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


def _deal_reason(fare, usual_price, limits, config):
    """Explain why a fare is a deal, or return None if it isn't."""
    if usual_price is None:
        return _under_limit_reason(fare, limits)
    discount = 1 - fare.price / usual_price
    if discount < config["min_discount"]:
        return None
    return f"{discount:.0%} below the usual ${usual_price:,.0f}"


def _under_limit_reason(fare, limits):
    limit = limits.get(fare.region)
    if limit is None or fare.price > limit:
        return None
    return f"Under our ${limit:,.0f} limit for {fare.region}"
