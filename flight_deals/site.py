"""Build the homepage from the saved fares and deals."""

import shutil
from collections import defaultdict
from datetime import timedelta
from html import escape
from pathlib import Path
from string import Template

from flight_deals.formatting import (
    format_date,
    format_place,
    format_price,
    format_reason,
    format_region_title,
    format_trip,
    google_flights_url,
    searchable,
)
from flight_deals.settings import DATA_DIR, SITE_DIR, load_config, local_today
from flight_deals.storage import FareStore

TEMPLATE_PATH = Path(__file__).parent / "template.html"
ASSETS_DIR = Path(__file__).parent / "assets"
DAYS_TO_SHOW_DEALS = 14
EXPIRED_ABOVE = 1.1  # a deal has expired once the price is over 10% higher


def main():
    config = load_config()
    page = build_page(FareStore(DATA_DIR), config, local_today(config))
    shutil.copytree(ASSETS_DIR, SITE_DIR, dirs_exist_ok=True)
    (SITE_DIR / "index.html").write_text(page, encoding="utf-8")


def build_page(store, config, today):
    fares = sorted(store.latest_prices(), key=lambda fare: fare.price)
    nonstop_airports = _nonstop_airports(fares, store.nonstops())
    template = Template(TEMPLATE_PATH.read_text(encoding="utf-8"))
    return template.substitute(
        title=escape(config["site_title"]),
        site_url=escape(config["site_url"]),
        currency=escape(config["currency"]),
        telegram=_telegram_button(config["telegram_channel"]),
        deals=_deals_section(
            _current_deals(store.deals(), today), fares, nonstop_airports, config["origin"]),
        fares=_fares_section(fares, nonstop_airports, config),
    )


def _nonstop_airports(fares, nonstops):
    """Listed airports whose city has nonstop flights, even from another airport.

    A city name only counts when the nonstop airport isn't listed itself. That covers
    London's LHR and LGW without mixing up the Portlands in Oregon and Maine.
    """
    listed = {fare.airport for fare in fares}
    airports = {fare.airport for fare in nonstops}
    places = {fare.place for fare in nonstops if fare.airport not in listed}
    return airports | {fare.airport for fare in fares if fare.place in places}


def _current_deals(deals, today):
    """Recent deals that can still be booked, newest first and then cheapest."""
    cutoff = today - timedelta(days=DAYS_TO_SHOW_DEALS)
    current = [deal for deal in deals if deal.seen_on >= cutoff and deal.departs >= today]
    newest_per_airport = {
        deal.airport: deal for deal in sorted(current, key=lambda deal: deal.seen_on)
    }
    return sorted(
        newest_per_airport.values(),
        key=lambda deal: (-deal.seen_on.toordinal(), deal.price))


def _telegram_button(channel):
    if not channel:
        return ""
    return (f'<p class="actions"><a class="button" href="https://t.me/{escape(channel)}">'
            "Get deals on Telegram</a></p>")


def _deals_section(deals, fares, nonstop_airports, origin):
    if not deals:
        return "<p>Nothing unusually cheap in the last two weeks.</p>"
    fares_now = {fare.airport: fare for fare in fares}
    active, expired = [], []
    for deal in deals:
        fare_now = fares_now.get(deal.airport)
        is_expired = _is_expired(deal, fare_now)
        note = f"{format_reason(deal)}. {_deal_status(deal, fare_now)}"
        item = _fare_item(deal, nonstop_airports, origin, note, is_expired)
        (expired if is_expired else active).append(item)
    return f'<ul class="fares deals">{"".join(active + expired)}</ul>'


def _is_expired(deal, fare_now):
    return fare_now is None or fare_now.price > deal.price * EXPIRED_ABOVE


def _deal_status(deal, fare_now):
    found = f"Found {format_date(deal.seen_on)}"
    if fare_now is None:
        return f"{found}, but not seen in the latest check."
    if fare_now.seen_on == deal.seen_on:
        return f"{found}."
    if fare_now.price == deal.price:
        return f"{found}, still {format_price(deal.price)} in the latest check."
    return f"{found}, now from {format_price(fare_now.price)}."


def _fares_section(fares, nonstop_airports, config):
    if not fares:
        return "<p>Prices will appear here after the first daily check.</p>"
    regions = "".join(
        _region_group(name, group, nonstop_airports, config["origin"])
        for name, group in _by_region(fares, config["regions"]).items()
    )
    return f"""<p class="soft">Last checked {format_date(fares[0].seen_on)}.</p>
<label for="filter">Search by city, country, region or airport code</label>
<input id="filter" type="search" autocomplete="off">
<label class="check"><input id="nonstop" type="checkbox"> Only places with nonstop flights</label>
{regions}
<p id="none" hidden>No matching destinations in the latest check.</p>"""


def _by_region(fares, regions):
    """Group fares by region, in the order the regions have in the config."""
    groups = defaultdict(list)
    for fare in fares:
        groups[fare.region].append(fare)
    configured = [region["name"] for region in regions if region["name"] in groups]
    return {name: groups[name] for name in dict.fromkeys([*configured, *groups])}


def _region_group(name, fares, nonstop_airports, origin):
    """A collapsible list of fares, which must be sorted cheapest first."""
    places = "1 place" if len(fares) == 1 else f"{len(fares)} places"
    items = "".join(_fare_item(fare, nonstop_airports, origin) for fare in fares)
    return f"""
<details class="region"><summary><strong>{escape(format_region_title(name))}</strong>
<span class="soft count">{places} from {format_price(fares[0].price)}</span></summary>
<ul class="fares">{items}</ul></details>"""


def _fare_item(fare, nonstop_airports, origin, note="", is_expired=False):
    has_nonstop = fare.is_nonstop or fare.airport in nonstop_airports
    search_text = searchable(f"{format_place(fare)} {fare.airport} {fare.region}")
    note_html = f'<span class="note">{escape(note)}</span>' if note else ""
    badge = f'<span class="badge">{_nonstop_label(fare)}</span>' if has_nonstop else ""
    return f"""
<li data-place="{escape(search_text)}"{" data-nonstop" if has_nonstop else ""}{' class="expired"' if is_expired else ""}><a href="{escape(google_flights_url(fare, origin))}">
<span class="price">{format_price(fare.price)}</span>
<span class="place"><strong>{escape(fare.city)}</strong> {escape(fare.country)} {badge}</span>
<span class="details">{escape(format_trip(fare))}</span>
{note_html}
</a></li>"""


def _nonstop_label(fare):
    return "Nonstop" if fare.is_nonstop else "Nonstop available"


if __name__ == "__main__":
    main()
