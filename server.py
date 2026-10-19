#!/usr/bin/env python3
import argparse
import json
import pathlib
import re
import time
import urllib.parse
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


ROOT = pathlib.Path(__file__).resolve().parent
DEFAULT_PORT = 8765
MAX_STOCK_SYMBOLS = 20
STOCK_SYMBOL_RE = re.compile(r"^[A-Z0-9.^=-]{1,24}$")


def valid_port(value):
    try:
        port = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("port must be an integer") from exc
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError("port must be between 1 and 65535")
    return port


def parse_args():
    parser = argparse.ArgumentParser(description="Run the Jarvis Briefing local server.")
    parser.add_argument(
        "--port",
        type=valid_port,
        default=DEFAULT_PORT,
        help=f"Local port to serve on. Defaults to {DEFAULT_PORT}.",
    )
    return parser.parse_args()


def parse_stock_symbols(raw_symbols):
    requested_symbols = [
        symbol.strip().upper()
        for symbol in raw_symbols.split(",")
        if symbol.strip()
    ]
    if not requested_symbols:
        raise ValueError("No symbols provided")

    clean_symbols = list(dict.fromkeys(requested_symbols))
    if len(clean_symbols) > MAX_STOCK_SYMBOLS:
        raise ValueError(f"Too many symbols provided; maximum is {MAX_STOCK_SYMBOLS}")

    invalid_symbols = [
        symbol for symbol in clean_symbols
        if not STOCK_SYMBOL_RE.fullmatch(symbol)
    ]
    if invalid_symbols:
        raise ValueError(
            "Invalid stock symbol format: " + ", ".join(invalid_symbols)
        )
    return clean_symbols


def format_change_percent(current, previous):
    if not isinstance(current, (int, float)) or not isinstance(previous, (int, float)):
        return "N/A"
    if previous == 0:
        return "N/A"
    return f"{((current - previous) / previous) * 100:+.2f}%"


def stock_row_from_chart(result, fallback_symbol):
    meta = result.get("meta", {})
    quote = ((result.get("indicators", {}).get("quote") or [{}])[0])
    closes = [
        value for value in quote.get("close", [])
        if isinstance(value, (int, float))
    ]
    current = meta.get("regularMarketPrice")
    previous = meta.get("previousClose")
    if current is None and closes:
        current = closes[-1]
    if previous is None and len(closes) > 1:
        previous = closes[-2]

    updated = ""
    if meta.get("regularMarketTime"):
        updated = time.strftime(
            "%Y-%m-%d %H:%M",
            time.localtime(meta["regularMarketTime"])
        )

    symbol = meta.get("symbol", fallback_symbol).upper()
    return {
        "symbol": symbol,
        "name": meta.get("longName") or meta.get("shortName") or symbol,
        "price": f"{current:.2f}" if isinstance(current, (int, float)) else "N/A",
        "change": format_change_percent(current, previous),
        "updated": updated,
    }


def stock_row_from_payload(payload, symbol):
    chart = payload.get("chart") if isinstance(payload, dict) else None
    results = chart.get("result") if isinstance(chart, dict) else None
    if not isinstance(results, list) or not results or not isinstance(results[0], dict):
        raise ValueError(f"Stock data unavailable for {symbol}")
    return stock_row_from_chart(results[0], symbol)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/api/health":
            self.send_json({"status": "ok"})
            return
        if parsed.path == "/api/stocks":
            self.handle_stocks(parsed)
            return
        super().do_GET()

    def handle_stocks(self, parsed):
        params = urllib.parse.parse_qs(parsed.query)
        symbols = params.get("symbols", [""])[0]
        try:
            clean_symbols = parse_stock_symbols(symbols)
        except ValueError as exc:
            self.send_json({"error": str(exc)}, status=400)
            return

        try:
            stocks = []
            for symbol in clean_symbols:
                url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?range=5d&interval=1d"
                request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(request, timeout=12) as response:
                    payload = json.loads(response.read().decode("utf-8", errors="replace"))
                stocks.append(stock_row_from_payload(payload, symbol))
            self.send_json({"stocks": stocks})
        except Exception as exc:
            self.log_error("Stock refresh failed: %s", exc)
            self.send_json({"error": "Stock service is temporarily unavailable"}, status=502)

    def send_json(self, payload, status=200):
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(encoded)


if __name__ == "__main__":
    args = parse_args()
    print(f"Jarvis Briefing running at http://127.0.0.1:{args.port}/")
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()
