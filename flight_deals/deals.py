"""Decide which fares are deals."""

from collections import defaultdict
from dataclasses import asdict
from datetime import timedelta
from statistics import median

from flight_deals.fares import Deal, cheapest_by


def find_deals(fares, history, config):
    """Return deals, cheapest first."""
    usual_prices = _usual_prices(history, config["min_history_days"])
    deals = []
    for fare in fares:
        reason = _deal_reason(fare, usual_prices.get(fare.market), config)
        if reason:
            deals.append(Deal(**asdict(fare), reason=reason))
    return sorted(deals, key=lambda deal: deal.price)


def without_repeats(deals, published, today, config):
    """Drop deals published lately, unless the price has fallen a lot further."""
    cutoff = today - timedelta(days=config["repeat_days"])
    recent = cheapest_by(
        lambda deal: deal.market,
        (deal for deal in published if deal.seen_on > cutoff),
    )
    max_ratio = 1 - config["repeat_discount"]
    return [
        deal for deal in deals
        if deal.market not in recent
        or deal.price <= recent[deal.market].price * max_ratio
    ]


def _usual_prices(history, min_days):
    """Median daily price per market, for markets with enough days of history."""
    daily_cheapest = cheapest_by(lambda fare: (fare.market, fare.seen_on), history)
    prices = defaultdict(list)
    for fare in daily_cheapest.values():
        prices[fare.market].append(fare.price)
    return {
        market: median(daily) for market, daily in prices.items() if len(daily) >= min_days
    }


def _deal_reason(fare, usual_price, config):
    """Explain why a fare is a deal, or return None if it isn't."""
    if usual_price is None:
        return _under_limit_reason(fare, config)
    discount = 1 - fare.price / usual_price
    if discount < config["min_discount"]:
        return None
    return f"{discount:.0%} below the usual ${usual_price:,.0f}"


def _under_limit_reason(fare, config):
    limit = _price_limit(fare.country, config)
    if limit is None or fare.price > limit:
        return None
    return f"Under our ${limit:,.0f} limit for this region"


def _price_limit(country, config):
    for region in config["regions"]:
        if country in region["countries"]:
            return region["max_price"]
    return config.get("default_max_price")
