"""Post deals and a weekly roundup to a public Telegram channel."""

from html import escape
from urllib.parse import urlencode

from flight_deals.fares import cheapest_by
from flight_deals.flags import flag
from flight_deals.formatting import (
    format_price,
    format_reason,
    format_region_title,
    format_short_trip,
    google_flights_url,
)
from flight_deals.web import request_json

MAX_DEALS_PER_POST = 10


def deals_message(deals, config):
    """Describe the best deals. Expects them best first."""
    count = "1 new deal" if len(deals) == 1 else f"{len(deals)} new deals"
    shown = deals[:MAX_DEALS_PER_POST]
    hidden_count = len(deals) - len(shown)
    site_label = f"See {hidden_count} more on the site" if hidden_count else "All destinations"
    return "\n\n".join([
        f"✈️ <b>{count} from Vancouver</b>",
        *(_describe_deal(deal, config["origin"]) for deal in shown),
        f"Round trip in {config['currency']}. Prices change fast, and bags may cost extra.\n"
        + _link(config["site_url"], site_label),
    ])


def roundup_message(fares, config):
    """List the cheapest fare in each region, in the config's order."""
    cheapest = cheapest_by(lambda fare: fare.region, fares)
    names = [region["name"] for region in config["regions"] if region["name"] in cheapest]
    lines = [_describe_region(cheapest[name], config["origin"]) for name in names]
    return "\n\n".join([
        "🗓️ <b>This week's cheapest from Vancouver</b>",
        "\n".join(lines),
        f"Round trip in {config['currency']}. "
        + _link(config["site_url"], "See all destinations"),
    ])


def send_message(text, chat_id, bot_token):
    data = urlencode({
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "link_preview_options": '{"is_disabled": true}',
    }).encode()
    request_json(_api_url("sendMessage", bot_token), data)


def recent_private_chat_ids(bot_token):
    """People who messaged the bot in the last day, which is all Telegram keeps."""
    updates = request_json(_api_url("getUpdates", bot_token))["result"]
    chats = (update.get("message", {}).get("chat", {}) for update in updates)
    return {chat["id"] for chat in chats if chat.get("type") == "private"}


def _api_url(method, bot_token):
    return f"https://api.telegram.org/bot{bot_token}/{method}"


def _describe_deal(deal, origin):
    lines = [
        f"{flag(deal.country)} <b>{escape(deal.city)}, {format_price(deal.price)}</b>".strip(),
        escape(format_short_trip(deal)),
    ]
    if deal.usual_price:
        lines.append(format_reason(deal))
    lines.append(_link(google_flights_url(deal, origin), "See flights"))
    return "\n".join(lines)


def _describe_region(fare, origin):
    title = escape(format_region_title(fare.region))
    city = _link(google_flights_url(fare, origin), fare.city)
    place = f"{flag(fare.country)} {city}".strip()
    return f"<b>{title}:</b> {place}, {format_price(fare.price)}"


def _link(url, label):
    return f'<a href="{escape(url)}">{escape(label)}</a>'
