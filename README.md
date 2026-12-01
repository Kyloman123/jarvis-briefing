# Jarvis Briefing

A personal command-center dashboard for:

- Priority email briefing through Gmail read-only OAuth
- Selected stock watchlist
- Top news/manual briefing items
- Tasks, notes, and command capture

## Run Locally

The local server enables live stock refresh through `/api/stocks`.

```bash
python3 server.py
```

Then open:

```text
http://127.0.0.1:8765/
```

If port `8765` is already in use, choose another port:

```bash
python3 server.py --port 8770
```

Check the local server health endpoint:

```text
http://127.0.0.1:8765/api/health
```

Fetch live watchlist data from the local stock endpoint:

```text
http://127.0.0.1:8765/api/stocks?symbols=AAPL,NVDA,MSFT
```

Symbols are normalized to uppercase, duplicates are removed, and requests are limited to 20 symbols.

## Smoke Check

Run the non-network smoke check after setup to verify server option and stock-symbol validation:

```bash
python3 smoke_test.py
```

## Host On GitHub Pages

GitHub Pages can host the static app from `index.html`.

1. Push this repository to GitHub.
2. Open the repo on GitHub.
3. Go to **Settings** -> **Pages**.
4. Set **Source** to deploy from the `main` branch and `/root`.
5. Save.

Your hosted site will look like:

```text
https://YOUR_USERNAME.github.io/YOUR_REPO/
```

## Gmail Setup

Create a Google OAuth web client and add your hosted GitHub Pages origin to **Authorized JavaScript origins**.

For local use:

```text
http://127.0.0.1:8765
```

For GitHub Pages:

```text
https://YOUR_USERNAME.github.io
```

Paste the OAuth Client ID into **Sources** in the app, then click **Connect Gmail**.

## Data and Privacy

- Dashboard state, including imported email summaries, is stored in the browser's local storage on the current device.
- Gmail access tokens are kept in memory for the active page session and are not written to the repository or local server.
- The Python server binds to `127.0.0.1`, so it is available only from the local machine by default.
- Clear this site's browser data when using a shared computer.

## Hosted Stock Refresh Note

GitHub Pages is static hosting, so it cannot run `server.py`.

Live stock refresh works locally through the Python server. On GitHub Pages, the app will keep showing saved/fallback stock data unless you connect a hosted API proxy later.
