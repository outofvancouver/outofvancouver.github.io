"""Post deals to a public Telegram channel."""

from urllib.parse import urlencode

from flight_deals.formatting import (
    format_place,
    format_price,
    format_trip,
    google_flights_url,
)
from flight_deals.web import request_json

MAX_MESSAGE_LENGTH = 4000  # Telegram allows 4,096


def post_deals(deals, config, bot_token):
    for message in build_messages(deals, config):
        _send(message, config["telegram_channel"], bot_token)


def build_messages(deals, config):
    """Fit as many deals as possible into each message."""
    messages = []
    for deal in deals:
        text = _describe(deal, config)
        if messages and len(messages[-1]) + len(text) + 2 <= MAX_MESSAGE_LENGTH:
            messages[-1] += "\n\n" + text
        else:
            messages.append(text)
    return messages


def _describe(deal, config):
    return "\n".join([
        f"{format_place(deal)}: {format_price(deal.price)} {config['currency']} round trip",
        deal.reason,
        format_trip(deal),
        google_flights_url(deal, config["origin"]),
    ])


def _send(text, channel, bot_token):
    data = urlencode({
        "chat_id": f"@{channel}",
        "text": text,
        "link_preview_options": '{"is_disabled": true}',
    }).encode()
    request_json(f"https://api.telegram.org/bot{bot_token}/sendMessage", data)
