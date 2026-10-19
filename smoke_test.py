"""Run quick non-network checks for the Jarvis Briefing server."""

from __future__ import annotations

import argparse
from io import BytesIO

from server import (
    Handler,
    MAX_STOCK_SYMBOLS,
    format_change_percent,
    parse_stock_symbols,
    stock_row_from_chart,
    stock_row_from_payload,
    valid_port,
)


class FakeResponse:
    def __init__(self):
        self.status = None
        self.headers = {}
        self.wfile = BytesIO()

    def send_response(self, status):
        self.status = status

    def send_header(self, name, value):
        self.headers[name] = value

    def end_headers(self):
        pass


def assert_argparse_error(func, value: str, expected_message: str) -> None:
    try:
        func(value)
    except argparse.ArgumentTypeError as exc:
        if expected_message not in str(exc):
            raise AssertionError(f"Unexpected parser error: {exc}") from exc
    else:
        raise AssertionError(f"Expected {value!r} to fail validation.")


def assert_value_error(func, value: str, expected_message: str) -> None:
    try:
        func(value)
    except ValueError as exc:
        if expected_message not in str(exc):
            raise AssertionError(f"Unexpected validation error: {exc}") from exc
    else:
        raise AssertionError(f"Expected {value!r} to fail validation.")


def assert_formats_stock_row() -> None:
    result = {
        "meta": {"symbol": "msft", "shortName": "Microsoft"},
        "indicators": {"quote": [{"close": [99.0, None, 101.0]}]},
    }
    assert stock_row_from_chart(result, "MSFT") == {
        "symbol": "MSFT",
        "name": "Microsoft",
        "price": "101.00",
        "change": "+2.02%",
        "updated": "",
    }
    assert stock_row_from_chart({}, "MISSING") == {
        "symbol": "MISSING",
        "name": "MISSING",
        "price": "N/A",
        "change": "N/A",
        "updated": "",
    }


def assert_validates_stock_payload() -> None:
    payload = {
        "chart": {
            "result": [{
                "meta": {"symbol": "AAPL", "regularMarketPrice": 201.5},
                "indicators": {"quote": [{"close": []}]},
            }]
        }
    }
    assert stock_row_from_payload(payload, "AAPL")["price"] == "201.50"
    assert_value_error(
        lambda unused: stock_row_from_payload({"chart": {"result": None}}, "BAD"),
        "",
        "Stock data unavailable for BAD",
    )


def assert_json_response_headers() -> None:
    response = FakeResponse()
    Handler.send_json(response, {"status": "ok"})
    assert response.status == 200
    assert response.headers["Content-Type"] == "application/json; charset=utf-8"
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.wfile.getvalue() == b'{"status": "ok"}'


def assert_formats_change_percent() -> None:
    assert format_change_percent(105, 100) == "+5.00%"
    assert format_change_percent(95, 100) == "-5.00%"
    assert format_change_percent(None, 100) == "N/A"
    assert format_change_percent(100, 0) == "N/A"


def main() -> None:
    assert valid_port("8765") == 8765
    assert_argparse_error(valid_port, "0", "between 1 and 65535")
    assert_argparse_error(valid_port, "70000", "between 1 and 65535")
    assert_argparse_error(valid_port, "local", "must be an integer")

    assert parse_stock_symbols("aapl, BRK-B, ^gspc") == [
        "AAPL",
        "BRK-B",
        "^GSPC",
    ]
    assert parse_stock_symbols("aapl, AAPL, msft") == ["AAPL", "MSFT"]
    assert_value_error(parse_stock_symbols, "", "No symbols provided")
    assert_value_error(parse_stock_symbols, "AAPL,$BAD", "Invalid stock symbol")
    too_many_symbols = ",".join(f"TICK{i}" for i in range(MAX_STOCK_SYMBOLS + 1))
    assert_value_error(parse_stock_symbols, too_many_symbols, "Too many symbols")
    assert_formats_change_percent()
    assert_formats_stock_row()
    assert_validates_stock_payload()
    assert_json_response_headers()

    print("Smoke checks passed.")


if __name__ == "__main__":
    main()
