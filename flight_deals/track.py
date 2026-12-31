"""Check today's fares, then save them and any new deals.

With --once-a-day, do nothing if today's fares are already saved.
"""

import os
import sys
from dataclasses import replace

from flight_deals.deals import find_deals, without_repeats
from flight_deals.fares import cheapest_by
from flight_deals.serpapi import search_region, searchable_regions
from flight_deals.settings import DATA_DIR, load_config, local_today
from flight_deals.storage import FareStore
from flight_deals.telegram import deals_message, roundup_message, send_message
from flight_deals.web import RequestError


def main():
    api_key = os.environ.get("SERPAPI_KEY")
    if not api_key:
        sys.exit("Set SERPAPI_KEY first. See README.md.")
    config = load_config()
    today = local_today(config)
    store = FareStore(DATA_DIR)
    is_first_check_today = not store.has_prices_from(today)
    if "--once-a-day" in sys.argv and not is_first_check_today:
        print("Today's fares are already saved.")
        return

    fares = collect_fares(config, api_key, today)
    if not fares:
        sys.exit("No fares found, so nothing was saved.")
    deals = save_fares(fares, store, config, today)
    print(f"Saved {len(fares)} fares and {len(deals)} new deals")

    messages = [deals_message(deals, config)] if deals else []
    if is_first_check_today and is_roundup_day(today, config):
        messages.append(roundup_message(fares, config))
    announce(messages, config["telegram_channel"], os.environ.get("TELEGRAM_BOT_TOKEN"))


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


def is_roundup_day(today, config):
    return f"{today:%A}" == config["roundup_day"]


def announce(messages, channel, bot_token):
    if not channel or not bot_token:
        return
    try:
        for message in messages:
            send_message(message, f"@{channel}", bot_token)
    except RequestError as err:
        sys.exit(f"Telegram post failed: {err}")


if __name__ == "__main__":
    main()
