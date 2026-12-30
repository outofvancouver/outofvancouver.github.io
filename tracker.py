"""Track fares from one airport to everywhere and email the unusually cheap ones."""

import argparse
import csv
import json
import os
import smtplib
import sys
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date, timedelta
from email.message import EmailMessage
from pathlib import Path
from statistics import median

ROOT = Path(__file__).parent
API_URL = "https://serpapi.com/search"
PRICE_FIELDS = [
    "seen_on", "code", "name", "country", "start_date", "end_date",
    "price", "stops", "duration", "airline",
]
ALERT_FIELDS = ["sent_on", "code", "travel_month", "price"]


class FetchError(Exception):
    pass


# ---------- Fetching ----------

def months_to_scan(today, count):
    """0 means "any time in the next 6 months"; the rest are upcoming months."""
    upcoming = [(today.month - 1 + i) % 12 + 1 for i in range(1, count)]
    return [0, *upcoming]


def fetch_month(month, config, api_key):
    params = {
        "engine": "google_travel_explore",
        "departure_id": config["origin"],
        "currency": config["currency"],
        "gl": "ca",
        "hl": "en",
        "type": 1,
        "month": month,
        "travel_duration": config["travel_duration"],
        "stops": config["stops"],
        "travel_mode": 1,
        "api_key": api_key,
    }
    url = f"{API_URL}?{urllib.parse.urlencode(params)}"
    try:
        with urllib.request.urlopen(url, timeout=90) as response:
            body = json.load(response)
    except urllib.error.HTTPError as err:
        try:
            detail = json.load(err).get("error", err.reason)
        except (ValueError, AttributeError):
            detail = err.reason
        # Never include the URL in errors: it contains the API key.
        raise FetchError(f"HTTP {err.code}: {detail}") from None
    except (OSError, ValueError) as err:
        raise FetchError(type(err).__name__) from None

    error = body.get("error")
    if error and "any results" not in error:
        raise FetchError(error)
    return body.get("destinations", [])


def parse_destination(item, today):
    """Turn one API result into a row, or None if it has no usable fare."""
    code = (item.get("destination_airport") or {}).get("code")
    price = item.get("flight_price")
    start = item.get("start_date")
    if not code or not start or not isinstance(price, (int, float)) or price <= 0:
        return None
    return {
        "seen_on": today.isoformat(),
        "code": code,
        "name": item.get("name", code),
        "country": item.get("country", ""),
        "start_date": start,
        "end_date": item.get("end_date", ""),
        "price": float(price),
        "stops": item.get("number_of_stops", ""),
        "duration": item.get("flight_duration", ""),
        "airline": item.get("airline", ""),
    }


def fare_key(row):
    """Compare like with like: same destination, same travel month."""
    return row["code"], row["start_date"][:7]


def cheapest_per_key(rows):
    best = {}
    for row in rows:
        key = fare_key(row)
        if key not in best or row["price"] < best[key]["price"]:
            best[key] = row
    return list(best.values())


# ---------- Storage ----------

def read_csv(path):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["price"] = float(row["price"])
    return rows


def append_csv(path, fields, rows):
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    is_new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        if is_new:
            writer.writeheader()
        writer.writerows(rows)


def load_history(data_dir, today, days):
    """Prices seen before today, within the lookback window."""
    first = (today - timedelta(days=days)).isoformat()
    rows = []
    for path in sorted(data_dir.glob("prices-*.csv")):
        if path.stem.removeprefix("prices-") >= first[:7]:
            rows += read_csv(path)
    return [r for r in rows if first <= r["seen_on"] < today.isoformat()]


# ---------- Finding deals ----------

def price_cap(country, config):
    for region in config.get("regions", []):
        if country in region["countries"]:
            return region["max_price"]
    return config.get("default_max_price")


def find_deals(rows, history, config):
    daily = defaultdict(dict)  # key -> {day: cheapest price that day}
    for row in history:
        days = daily[fare_key(row)]
        day = row["seen_on"]
        days[day] = min(row["price"], days.get(day, row["price"]))

    deals = []
    for row in rows:
        past = list(daily[fare_key(row)].values())
        if len(past) >= config["min_history_days"]:
            normal = median(past)
            discount = 1 - row["price"] / normal
            if discount >= config["min_discount"]:
                reason = f"{discount:.0%} below the usual ${normal:,.0f}"
                deals.append({**row, "reason": reason})
        else:
            cap = price_cap(row["country"], config)
            if cap is not None and row["price"] <= cap:
                reason = f"under your ${cap:,.0f} limit (still learning normal prices)"
                deals.append({**row, "reason": reason})
    return sorted(deals, key=lambda d: d["price"])


def drop_recent_alerts(deals, alerts, today, config):
    """Skip deals already emailed lately, unless the price fell a lot further."""
    first = (today - timedelta(days=config["realert_days"])).isoformat()
    lowest = {}
    for alert in alerts:
        if alert["sent_on"] > first:
            key = (alert["code"], alert["travel_month"])
            lowest[key] = min(alert["price"], lowest.get(key, alert["price"]))
    return [
        d for d in deals
        if fare_key(d) not in lowest or d["price"] <= lowest[fare_key(d)] * 0.9
    ]


# ---------- Emailing ----------

def flights_link(deal, origin):
    query = f"Flights from {origin} to {deal['code']} on {deal['start_date']}"
    if deal["end_date"]:
        query += f" through {deal['end_date']}"
    return "https://www.google.com/travel/flights?" + urllib.parse.urlencode({"q": query})


def format_deals(deals, config):
    blocks = []
    for d in deals:
        dates = d["start_date"] + (f" to {d['end_date']}" if d["end_date"] else "")
        stops = {"": "", "0": ", nonstop", "1": ", 1 stop"}.get(
            str(d["stops"]), f", {d['stops']} stops")
        blocks.append(
            f"{d['name']}, {d['country']} ({d['code']}): "
            f"${d['price']:,.0f} {config['currency']} round trip\n"
            f"  {d['reason']}\n"
            f"  {dates}, {d['airline'] or 'airline not listed'}{stops}\n"
            f"  {flights_link(d, config['origin'])}"
        )
    footer = "Fares change quickly. Check the final price and bag fees before you book."
    return "\n\n".join([*blocks, footer])


def send_email(subject, body):
    """Send with Gmail SMTP. Returns False if email isn't set up."""
    user = os.environ.get("EMAIL_ADDRESS")
    password = os.environ.get("EMAIL_APP_PASSWORD")
    if not user or not password:
        return False
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = user
    message["To"] = os.environ.get("EMAIL_TO") or user
    message.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
        smtp.login(user, password)
        smtp.send_message(message)
    return True


# ---------- Main ----------

def run(config, data_dir, today, api_key, fetch=fetch_month, send=send_email):
    rows, failures = [], 0
    months = months_to_scan(today, config["searches_per_run"])
    for month in months:
        try:
            items = fetch(month, config, api_key)
        except FetchError as err:
            failures += 1
            print(f"Search for month {month} failed: {err}", file=sys.stderr)
            continue
        parsed = [r for r in (parse_destination(i, today) for i in items) if r]
        print(f"Month {month}: {len(parsed)} fares from {len(items)} results")
        rows += parsed

    if not rows:
        print("No fares found, so nothing was saved.", file=sys.stderr)
        return 1

    rows = cheapest_per_key(rows)
    history = load_history(data_dir, today, config["history_days"])
    append_csv(data_dir / f"prices-{today:%Y-%m}.csv", PRICE_FIELDS, rows)

    alerts_path = data_dir / "alerts.csv"
    deals = find_deals(rows, history, config)
    deals = drop_recent_alerts(deals, read_csv(alerts_path), today, config)
    print(f"Saved {len(rows)} fares; {len(deals)} new deals")

    if deals:
        body = format_deals(deals, config)
        print("\n" + body)
        plural = "s" if len(deals) != 1 else ""
        subject = (f"{len(deals)} flight deal{plural} from {config['origin']}: "
                   f"{deals[0]['name']} ${deals[0]['price']:,.0f}")
        if send(subject, body):
            # Recorded only after sending, so a failed email is retried next run.
            append_csv(alerts_path, ALERT_FIELDS, [
                {"sent_on": today.isoformat(), "code": d["code"],
                 "travel_month": d["start_date"][:7], "price": d["price"]}
                for d in deals
            ])
        else:
            print("\nEmail isn't set up, so these deals were only printed.")
    return 1 if failures == len(months) else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test-email", action="store_true",
                        help="send a test email without using any searches")
    args = parser.parse_args()

    if args.test_email:
        if send_email("Flight tracker test", "Your flight tracker can email you."):
            print("Test email sent.")
            return 0
        print("Set EMAIL_ADDRESS and EMAIL_APP_PASSWORD first.", file=sys.stderr)
        return 1

    api_key = os.environ.get("SERPAPI_KEY")
    if not api_key:
        print("Set SERPAPI_KEY first. See README.md.", file=sys.stderr)
        return 1
    config = tomllib.loads((ROOT / "config.toml").read_text(encoding="utf-8"))
    return run(config, ROOT / "data", date.today(), api_key)


if __name__ == "__main__":
    sys.exit(main())
