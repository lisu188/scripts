#!/usr/bin/env python3

import json
import os
from html.parser import HTMLParser
from pathlib import Path
from time import sleep
from urllib import request
from urllib.parse import quote


def load_config():
    config_path = Path(os.environ.get("STOCK_CONFIG", "stock.json")).expanduser()
    if not config_path.is_file():
        raise SystemExit(
            f"Stock configuration not found: {config_path}. "
            "Copy stock.example.json to stock.json and edit it locally."
        )
    return json.loads(config_path.read_text(encoding="utf-8"))


def main():
    data = load_config()
    stocks = data["stocks"]
    current_values = {symbol: -1 for symbol in stocks}

    while True:
        do_print = False
        for symbol in stocks:
            stock_value = get_stock(symbol)
            if stock_value != current_values[symbol]:
                do_print = True
                current_values[symbol] = stock_value
                stock_count = stocks[symbol]
                stock_total = stock_value * stock_count
                print(symbol, stock_count, stock_value, stock_total)

        if do_print:
            summary = data["free"]
            start = data["start"]
            print()
            print("Free Float:", summary)
            for symbol in stocks:
                summary += current_values[symbol] * stocks[symbol]
            print("Stock Total:", summary)
            print("Total Profit:", f"{(summary - start) / start * 100:.2f}%")
            print()

        sleep(10)


def get_stock(symbol):
    class StockParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.found = False
            self.stock = None

        def handle_starttag(self, tag, attrs):
            if any(name == "class" and value == "profilLast" for name, value in attrs):
                self.found = True

        def handle_data(self, data):
            if self.found:
                self.found = False
                self.stock = float(data[:-10].replace(",", "."))

    url = f"https://www.bankier.pl/inwestowanie/profile/quote.html?symbol={quote(symbol)}"
    req = request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with request.urlopen(req, timeout=15) as response:
        parser = StockParser()
        parser.feed(response.read().decode("utf-8", errors="replace"))
    if parser.stock is None:
        raise RuntimeError(f"Could not parse stock quote for {symbol}.")
    return parser.stock


if __name__ == "__main__":
    main()
