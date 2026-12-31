"""Save fares and deals as CSV files, with one price file per month."""

import csv
from dataclasses import asdict, fields
from datetime import date, timedelta

from flight_deals.fares import Deal, Fare, cheapest_by


class FareStore:
    def __init__(self, data_dir):
        self._data_dir = data_dir
        self._deals_path = data_dir / "deals.csv"
        self._nonstops_path = data_dir / "nonstops.csv"

    def add_prices(self, fares, today):
        _append(self._data_dir / f"prices-{today:%Y-%m}.csv", Fare, fares)

    def add_deals(self, deals):
        _append(self._deals_path, Deal, deals)

    def replace_nonstops(self, fares):
        self._nonstops_path.unlink(missing_ok=True)
        _append(self._nonstops_path, Fare, fares)

    def nonstops(self):
        return _read(self._nonstops_path, Fare)

    def deals(self):
        return _read(self._deals_path, Deal)

    def has_prices_from(self, day):
        return any(fare.seen_on == day for fare in self.latest_prices())

    def prices_before(self, today, days):
        """Prices seen in the given number of days before today."""
        first_day = today - timedelta(days=days)
        first_file = f"prices-{first_day:%Y-%m}.csv"
        recent_files = [path for path in self._price_files() if path.name >= first_file]
        fares = [fare for path in recent_files for fare in _read(path, Fare)]
        return [fare for fare in fares if first_day <= fare.seen_on < today]

    def latest_prices(self):
        """The cheapest fare per airport on the most recent day that has any."""
        files = self._price_files()
        fares = _read(files[-1], Fare) if files else []
        last_day = max((fare.seen_on for fare in fares), default=None)
        latest = (fare for fare in fares if fare.seen_on == last_day)
        return list(cheapest_by(lambda fare: fare.airport, latest).values())

    def _price_files(self):
        return sorted(self._data_dir.glob("prices-*.csv"))


def _append(path, record_type, records):
    if not records:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    is_new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, [field.name for field in fields(record_type)])
        if is_new:
            writer.writeheader()
        writer.writerows(asdict(record) for record in records)


def _read(path, record_type):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as file:
        return [_from_row(row, record_type) for row in csv.DictReader(file)]


def _from_row(row, record_type):
    values = {
        **row,
        "seen_on": date.fromisoformat(row["seen_on"]),
        "departs": date.fromisoformat(row["departs"]),
        "returns": date.fromisoformat(row["returns"]) if row["returns"] else None,
        "price": float(row["price"]),
        "stops": int(row["stops"]) if row["stops"] else None,
    }
    if record_type is Deal:
        values["usual_price"] = _optional_float(row["usual_price"])
        values["price_limit"] = _optional_float(row["price_limit"])
    return record_type(**values)


def _optional_float(text):
    return float(text) if text else None
