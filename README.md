# Out of Vancouver

Checks fares from Vancouver to everywhere once a day and publishes the unusually cheap ones on a public homepage. It runs free on GitHub Actions and GitHub Pages, and uses only Python's standard library.

## Setup

1. Make sure this repo is **public**. GitHub Pages needs that on the free plan.
2. Open **Settings > Pages** and set **Source** to **GitHub Actions**.
3. Create a free [SerpApi](https://serpapi.com/users/sign_up) account. Add your key under **Settings > Secrets and variables > Actions** as `SERPAPI_KEY`. Secrets stay hidden even in a public repo.
4. Open **Actions > Track fares and publish site > Run workflow**.

The site is at <https://outofvancouver.github.io> and updates once a day, usually in the morning.

### Optional: Telegram channel

1. In Telegram, message **@BotFather**, send `/newbot`, and copy the token.
2. Create a **public** channel and add the bot as an admin that can post.
3. Add the token as a repo secret named `TELEGRAM_BOT_TOKEN`.
4. Set `telegram_channel` in `config.toml` to the channel's name. The site then shows a join button. Without a channel, people can only see deals by visiting the site.

### Optional: private alerts when a run fails

1. In Telegram, send your bot any message.
2. Within a day, open **Actions > Track fares and publish site > Run workflow** and choose `send-chat-ids`. The bot replies with your chat ID.
3. Add it as a repo secret named `TELEGRAM_OWNER_CHAT_ID`.
4. Run the workflow again with `test-alert`. It fails on purpose, and the bot should message you.

## How it decides

- Each run searches 7 regions for the cheapest fare to each destination in the next 6 months.
- Each fare is compared with the usual (median) price for the same destination. A fare at least 30% below it is a deal.
- Until a destination has 7 days of history, the price limits in `config.toml` are used instead.
- The same deal isn't published again for 7 days unless it drops at least another 10%.

On Telegram, days without new deals get no post. Each Sunday it also posts the cheapest fare in each region.

Change any of this in `config.toml`. Prices and deals are saved in `data/`.

## Limits

- It sees only the destinations that Google's Explore page returns, not every possible route. South America, Africa and Central America aren't searched, to stay within the free plan.
- It tracks one trip length at a time, one week by default. If you change the trip length, airport, stops or currency, delete `data/`, because old prices won't be comparable.
- SerpApi reads Google's pages, so results can change or stop without warning.
- Fares may not include bags and can change before anyone books.

## Code map

| File in `flight_deals/` | Job |
|---|---|
| `schedule.py` | Decides what a scheduled run should do |
| `track.py` | Runs the daily check |
| `check_nonstops.py` | Finds places with nonstop flights, twice a month |
| `serpapi.py` | Searches for fares |
| `deals.py` | Decides which fares are deals |
| `storage.py` | Reads and writes `data/` |
| `telegram.py` | Posts deals to Telegram |
| `owner_alerts.py` | Messages you privately when a run fails |
| `site.py`, `template.html`, `assets/` | Build the homepage and its icons |
| `fares.py`, `formatting.py`, `flags.py`, `web.py`, `settings.py` | Shared pieces |

## Run it yourself

Needs Python 3.11 or later.

```sh
export SERPAPI_KEY=your-key
python -m flight_deals.track
python -m flight_deals.site    # writes _site/index.html
```

Run the tests, which use no searches, with `pip install pytest`, then `pytest`.
