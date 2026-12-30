# YVR flight deals

Checks fares from Vancouver to everywhere once a day and emails you the unusually cheap ones. It runs free on GitHub Actions and uses only Python's standard library.

## Setup

1. Create a free [SerpApi](https://serpapi.com/users/sign_up) account and copy your API key.
2. Create a [Gmail app password](https://myaccount.google.com/apppasswords). This needs 2-Step Verification, and your normal Gmail password won't work.
3. In this repo, open **Settings > Secrets and variables > Actions** and add:

   | Secret | Value |
   |---|---|
   | `SERPAPI_KEY` | Your SerpApi key |
   | `EMAIL_ADDRESS` | The Gmail address that sends alerts |
   | `EMAIL_APP_PASSWORD` | The app password |
   | `EMAIL_TO` | Optional: where to send alerts, if different |

4. Open **Actions > Track fares > Run workflow**. Tick the test email box to check email first, then run it again without the box for a real scan.

After that it runs every morning. Without the email secrets, deals appear only in the run's log.

## How it decides

- Each run makes 6 searches: one for any time in the next 6 months, and one for each of the next 5 months.
- Each fare is compared with the median for the same destination and travel month. A fare at least 30% below it is a deal.
- Until a destination and month has 14 days of history, the price limits in `config.toml` are used instead.
- The same deal isn't emailed again for 7 days unless it drops at least another 10%.

Change any of this in `config.toml`. Prices are saved in `data/`.

## Limits

- It sees only the destinations that Google's Explore page returns, not every possible route.
- It tracks one trip length at a time, one week by default. If you change the trip length, airport, stops or currency, delete `data/`, because old prices won't be comparable.
- SerpApi reads Google's pages, so results can change or stop without warning.
- Fares may not include bags and can change before you book.

## Run it yourself

Needs Python 3.11 or later.

```sh
export SERPAPI_KEY=your-key
python tracker.py
```

Run the tests, which use no searches, with `pip install pytest`, then `pytest`.
