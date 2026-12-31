"""Tell the site's owner privately on Telegram when a run fails.

Run with "failed" to send the alert, or "send-chat-ids" to tell everyone who has
just messaged the bot their chat ID. The owner saves theirs as a repo secret, and
it's sent privately because this repo's logs are public.
"""

import os
import sys

from flight_deals.telegram import recent_private_chat_ids, send_message
from flight_deals.web import RequestError


def main():
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not bot_token:
        sys.exit("Set TELEGRAM_BOT_TOKEN first. See README.md.")
    try:
        if sys.argv[1:] == ["send-chat-ids"]:
            send_chat_ids(bot_token)
        elif sys.argv[1:] == ["failed"]:
            alert_owner(os.environ.get("TELEGRAM_OWNER_CHAT_ID"), bot_token)
        else:
            sys.exit(__doc__)
    except RequestError as err:
        sys.exit(f"Telegram message failed: {err}")


def send_chat_ids(bot_token):
    chat_ids = recent_private_chat_ids(bot_token)
    for chat_id in chat_ids:
        send_message(f"Your chat ID is <code>{chat_id}</code>", chat_id, bot_token)
    print(f"Replied to {len(chat_ids)} chats")


def alert_owner(owner_chat_id, bot_token):
    if not owner_chat_id:
        print("TELEGRAM_OWNER_CHAT_ID isn't set, so no alert was sent.")
        return
    run_url = os.environ.get("RUN_URL", "")
    text = f'⚠️ Out of Vancouver: a run failed. <a href="{run_url}">See what happened</a>'
    send_message(text, owner_chat_id, bot_token)


if __name__ == "__main__":
    main()
