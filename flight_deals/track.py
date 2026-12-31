"""Check today's fares, then save them and any new deals."""

import os
import sys
from dataclasses import replace

from flight_deals.deals import find_deals, without_repeats
from flight_deals.fares import cheapest_by
from flight_deals.serpapi import search_region
from flight_deals.settings import DATA_DIR, load_config, local_today
from flight_deals.storage import FareStore
from flight_deals.telegram import post_deals
from flight_deals.web import RequestError


def main():
    api_key = os.environ.get("SERPAPI_KEY")
    if not api_key:
        sys.exit("Set SERPAPI_KEY first. See README.md.")
    config = load_config()
    today = local_today(config)

    fares = collect_fares(config, api_key, today)
    if not fares:
        sys.exit("No fares found, so nothing was saved.")
    deals = save_fares(fares, FareStore(DATA_DIR), config, today)
    print(f"Saved {len(fares)} fares and {len(deals)} new deals")
    announce(deals, config, os.environ.get("TELEGRAM_BOT_TOKEN"))


def collect_fares(config, api_key, today):
    """Return the cheapest fare per airport. A failed search doesn't stop the rest."""
    fares = []
    for region in searchable_regions(config["regions"]):
        try:
            found = search_region(region, config, api_key, today)
        except RequestError as err:
            print(f"{region['name']}: search failed: {err}", file=sys.stderr)
            continue
        print(f"{region['name']}: {len(found)} fares")
        fares += found
    fares = assign_regions(fares, config["regions"])
    return list(cheapest_by(lambda fare: fare.airport, fares).values())


def searchable_regions(regions):
    return [region for region in regions if "area_id" in region]


def assign_regions(fares, regions):
    """Move each fare to the region that lists its airport or country, if one does."""
    return [replace(fare, region=_home_region(fare, regions)) for fare in fares]


def _home_region(fare, regions):
    for region in regions:
        has_airport = fare.airport in region.get("airports", [])
        if has_airport or fare.country in region.get("countries", []):
            return region["name"]
    return fare.region


def save_fares(fares, store, config, today):
    """Save today's fares and return the new deals among them."""
    history = store.prices_before(today, config["history_days"])
    deals = without_repeats(
        find_deals(fares, history, config), store.deals(), today, config)
    store.add_prices(fares, today)
    store.add_deals(deals)
    return deals


def announce(deals, config, bot_token):
    if not deals or not config["telegram_channel"] or not bot_token:
        return
    try:
        post_deals(deals, config, bot_token)
    except RequestError as err:
        sys.exit(f"Telegram post failed: {err}")


if __name__ == "__main__":
    main()
