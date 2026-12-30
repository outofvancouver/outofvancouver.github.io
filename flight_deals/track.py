"""Check today's fares, then save them and any new deals."""

import os
import sys
from datetime import date

from flight_deals.deals import find_deals, without_repeats
from flight_deals.fares import cheapest_by
from flight_deals.serpapi import months_to_search, search_fares
from flight_deals.settings import DATA_DIR, load_config
from flight_deals.storage import FareStore
from flight_deals.telegram import post_deals
from flight_deals.web import RequestError


def main():
    api_key = os.environ.get("SERPAPI_KEY")
    if not api_key:
        sys.exit("Set SERPAPI_KEY first. See README.md.")
    config, today = load_config(), date.today()

    fares = collect_fares(config, api_key, today)
    if not fares:
        sys.exit("No fares found, so nothing was saved.")
    deals = save_fares(fares, FareStore(DATA_DIR), config, today)
    print(f"Saved {len(fares)} fares and {len(deals)} new deals")
    announce(deals, config, os.environ.get("TELEGRAM_BOT_TOKEN"))


def collect_fares(config, api_key, today):
    """Return the cheapest fare per market. A failed search doesn't stop the rest."""
    fares = []
    for month in months_to_search(today, config["searches_per_run"]):
        try:
            fares += search_fares(month, config, api_key, today)
        except RequestError as err:
            print(f"Search for month {month} failed: {err}", file=sys.stderr)
    return list(cheapest_by(lambda fare: fare.market, fares).values())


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
