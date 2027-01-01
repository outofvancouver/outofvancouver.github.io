"""Print which task a scheduled run should do: daily, nonstop or none.

GitHub starts scheduled runs hours late or skips them, so the workflow tries many
times a day and this picks whatever is still due.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from flight_deals.settings import DATA_DIR, load_config
from flight_deals.storage import FareStore


def main():
    config = load_config()
    now = datetime.now(ZoneInfo(config["timezone"]))
    print(choose_task(FareStore(DATA_DIR), now, config["earliest_hour"]))


def choose_task(store, now, earliest_hour):
    if now.hour < earliest_hour:
        return "none"
    if not store.has_prices_from(now.date()):
        return "daily"
    if _is_nonstop_check_due(store, now.date()):
        return "nonstop"
    return "none"


def _is_nonstop_check_due(store, today):
    """It's due once from the 1st of each month and once from the 15th."""
    period_start = today.replace(day=15 if today.day >= 15 else 1)
    return all(fare.seen_on < period_start for fare in store.nonstops())


if __name__ == "__main__":
    main()
