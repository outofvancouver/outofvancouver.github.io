"""Find which destinations have nonstop flights, even if their cheapest fare has a stop."""

import os
import sys

from flight_deals.serpapi import NONSTOP_ONLY, search_region, searchable_regions
from flight_deals.settings import DATA_DIR, load_config, local_today
from flight_deals.storage import FareStore
from flight_deals.web import RequestError


def main():
    api_key = os.environ.get("SERPAPI_KEY")
    if not api_key:
        sys.exit("Set SERPAPI_KEY first. See README.md.")
    config = load_config()
    try:
        fares = find_nonstops(config, api_key, local_today(config))
    except RequestError as err:
        sys.exit(f"Nonstop check failed, so the last list was kept: {err}")
    FareStore(DATA_DIR).replace_nonstops(fares)
    print(f"Saved {len(fares)} destinations with nonstop flights")


def find_nonstops(config, api_key, today):
    nonstop_config = config | {"stops": NONSTOP_ONLY}
    return [
        fare
        for region in searchable_regions(config["regions"])
        for fare in search_region(region, nonstop_config, api_key, today)
        if fare.is_nonstop
    ]


if __name__ == "__main__":
    main()
