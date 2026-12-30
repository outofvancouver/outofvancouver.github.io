"""Build the homepage from the saved fares and deals."""

import shutil
from datetime import timedelta
from html import escape
from pathlib import Path
from string import Template

from flight_deals.fares import cheapest_by
from flight_deals.formatting import (
    format_date,
    format_place,
    format_price,
    format_trip,
    google_flights_url,
)
from flight_deals.settings import DATA_DIR, SITE_DIR, load_config, local_today
from flight_deals.storage import FareStore

TEMPLATE_PATH = Path(__file__).parent / "template.html"
ASSETS_DIR = Path(__file__).parent / "assets"
DAYS_TO_SHOW_DEALS = 14


def main():
    config = load_config()
    page = build_page(FareStore(DATA_DIR), config, local_today(config))
    shutil.copytree(ASSETS_DIR, SITE_DIR, dirs_exist_ok=True)
    (SITE_DIR / "index.html").write_text(page, encoding="utf-8")


def build_page(store, config, today):
    fares = cheapest_by(lambda fare: fare.airport, store.latest_prices()).values()
    template = Template(TEMPLATE_PATH.read_text(encoding="utf-8"))
    return template.substitute(
        title=escape(config["site_title"]),
        currency=escape(config["currency"]),
        telegram=_telegram_button(config["telegram_channel"]),
        deals=_deals_section(_current_deals(store.deals(), today), config["origin"]),
        fares=_fares_section(sorted(fares, key=lambda fare: fare.price), config["origin"]),
    )


def _current_deals(deals, today):
    """Recent deals that can still be booked, newest first and then cheapest."""
    cutoff = today - timedelta(days=DAYS_TO_SHOW_DEALS)
    current = [deal for deal in deals if deal.seen_on >= cutoff and deal.departs >= today]
    return sorted(current, key=lambda deal: (-deal.seen_on.toordinal(), deal.price))


def _telegram_button(channel):
    if not channel:
        return ""
    return (f'<p class="actions"><a class="button" href="https://t.me/{escape(channel)}">'
            "Get deals on Telegram</a></p>")


def _deals_section(deals, origin):
    if not deals:
        return "<p>Nothing unusually cheap in the last two weeks.</p>"
    items = [
        _fare_item(deal, origin, note=f"{deal.reason}. Found {format_date(deal.seen_on)}.")
        for deal in deals
    ]
    return f'<ul class="fares deals">{"".join(items)}</ul>'


def _fares_section(fares, origin):
    if not fares:
        return "<p>Prices will appear here after the first daily check.</p>"
    items = "".join(_fare_item(fare, origin) for fare in fares)
    return f"""<p class="soft">Last checked {format_date(fares[0].seen_on)}.</p>
<label for="filter">Filter by city, country or airport code</label>
<input id="filter" type="search" autocomplete="off">
<ul class="fares" id="all">{items}</ul>
<p id="none" hidden>No matching destinations in the latest check.</p>"""


def _fare_item(fare, origin, note=""):
    search_text = f"{format_place(fare)} {fare.airport}".lower()
    note_html = f'<span class="note">{escape(note)}</span>' if note else ""
    return f"""
<li data-place="{escape(search_text)}"><a href="{escape(google_flights_url(fare, origin))}">
<span class="price">{format_price(fare.price)}</span>
<span class="place"><strong>{escape(fare.city)}</strong> {escape(fare.country)}</span>
<span class="details">{escape(format_trip(fare))}</span>
{note_html}
</a></li>"""


if __name__ == "__main__":
    main()
