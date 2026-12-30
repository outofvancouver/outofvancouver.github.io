"""Build the public homepage and RSS feed from the saved prices and deals."""

import os
import sys
import tomllib
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
from html import escape
from pathlib import Path

import tracker

SHOW_DEALS_FOR_DAYS = 14


def site_url():
    """https://owner.github.io/repo/, worked out from the repo running this."""
    owner, _, repo = os.environ.get("GITHUB_REPOSITORY", "example/example").partition("/")
    return f"https://{owner.lower()}.github.io/{repo}/"


def latest_prices(data_dir):
    files = sorted(data_dir.glob("prices-*.csv"))
    rows = tracker.read_csv(files[-1]) if files else []
    if not rows:
        return None, []
    last_day = max(r["seen_on"] for r in rows)
    best = {}
    for row in rows:
        if row["seen_on"] == last_day:
            if row["code"] not in best or row["price"] < best[row["code"]]["price"]:
                best[row["code"]] = row
    return last_day, sorted(best.values(), key=lambda r: r["price"])


def recent_deals(data_dir, today):
    first = (today - timedelta(days=SHOW_DEALS_FOR_DAYS)).isoformat()
    deals = [d for d in tracker.read_csv(data_dir / "deals.csv")
             if d["seen_on"] >= first and d["start_date"] >= today.isoformat()]
    deals.sort(key=lambda d: d["price"])
    return sorted(deals, key=lambda d: d["seen_on"], reverse=True)


def pretty(day):
    d = date.fromisoformat(day)
    return f"{d:%b} {d.day}, {d.year}"


def trip_dates(row):
    text = pretty(row["start_date"])
    return f"{text} to {pretty(row['end_date'])}" if row["end_date"] else f"Leaves {text}"


def fare_item(row, config, note=""):
    details = [trip_dates(row), row["airline"], tracker.stops_text(row["stops"])]
    place = ", ".join(p for p in (row["name"], row["country"]) if p)
    return f"""<li data-place="{escape(place.lower())} {escape(row['code'].lower())}">
<a href="{escape(tracker.flights_link(row, config['origin']))}">
<span class="price">${row['price']:,.0f}</span>
<span class="place"><strong>{escape(row['name'])}</strong> {escape(row['country'])}</span>
<span class="details">{escape(' · '.join(d for d in details if d))}</span>
{f'<span class="note">{escape(note)}</span>' if note else ''}
</a></li>"""


def build_page(deals, last_day, fares, config, url):
    feed = f"{url}feed.xml"
    channel = config.get("telegram_channel", "").lstrip("@")
    telegram = (f'<a class="button" href="https://t.me/{escape(channel)}">Join on Telegram</a>'
                if channel else "")
    if deals:
        deal_html = '<ul class="fares deals">' + "\n".join(
            fare_item(d, config, f"{d['reason']}. Found {pretty(d['seen_on'])}.") for d in deals
        ) + "</ul>"
    else:
        deal_html = ("<p>Nothing unusually cheap in the last two weeks. "
                     "Subscribe to hear when something turns up.</p>")
    if fares:
        fares_html = f"""<label for="filter">Filter by city, country or airport code</label>
<input id="filter" type="search" autocomplete="off">
<ul class="fares" id="all">{''.join(fare_item(f, config) for f in fares)}</ul>
<p id="none" hidden>No matching destinations in the latest check.</p>"""
        checked = f"Last checked {pretty(last_day)}."
    else:
        fares_html = "<p>Prices will appear here after the first daily check.</p>"
        checked = "The first check hasn't run yet."
    template = (tracker.ROOT / "template.html").read_text(encoding="utf-8")
    for name, value in {
        "TITLE": escape(config["site_title"]), "FEED": escape(feed),
        "TELEGRAM": telegram, "CHECKED": checked, "CURRENCY": escape(config["currency"]),
        "DEALS": deal_html, "FARES": fares_html,
    }.items():
        template = template.replace("{{" + name + "}}", value)
    return template


def build_feed(deals, config, url):
    items = []
    for d in deals:
        found = datetime.fromisoformat(d["seen_on"]).replace(hour=15, tzinfo=timezone.utc)
        title = f"{d['name']}, {d['country']}: ${d['price']:,.0f} {config['currency']} round trip"
        text = f"{d['reason']}. {trip_dates(d)}. Fares change quickly, so check the final price."
        guid = f"{d['seen_on']}-{d['code']}-{d['start_date']}-{d['price']:.0f}"
        items.append(f"""<item>
<title>{escape(title)}</title>
<link>{escape(tracker.flights_link(d, config['origin']))}</link>
<guid isPermaLink="false">{escape(guid)}</guid>
<pubDate>{format_datetime(found)}</pubDate>
<description>{escape(text)}</description>
</item>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>
<title>{escape(config['site_title'])}</title>
<link>{escape(url)}</link>
<description>Unusually cheap flights from Vancouver</description>
<atom:link href="{escape(url)}feed.xml" rel="self" type="application/rss+xml"/>
{''.join(items)}
</channel></rss>
"""


def build(config, data_dir, out_dir, today, url):
    deals = recent_deals(data_dir, today)
    last_day, fares = latest_prices(data_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    page = build_page(deals, last_day, fares, config, url)
    (out_dir / "index.html").write_text(page, encoding="utf-8")
    (out_dir / "feed.xml").write_text(build_feed(deals, config, url), encoding="utf-8")
    print(f"Built site with {len(deals)} deals and {len(fares)} destinations")


if __name__ == "__main__":
    settings = tomllib.loads((tracker.ROOT / "config.toml").read_text(encoding="utf-8"))
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else tracker.ROOT / "_site"
    build(settings, tracker.ROOT / "data", output, date.today(), site_url())
