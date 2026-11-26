import json
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone

import pandas as pd

BASE_URL = "https://api.binance.com/api/v3/klines"
SYMBOL = "BTCUSDT"
INTERVAL = "4h"


def download_btc_data(output_file="BTCUSDT_4h.csv"):

    start_time = int(
        datetime(2017, 8, 17, tzinfo=timezone.utc).timestamp() * 1000
    )

    all_candles = []

    print("Starting BTC/USDT historical data download...")

    while True:

        params = {
            "symbol": SYMBOL,
            "interval": INTERVAL,
            "startTime": start_time,
            "limit": 1000
        }

        url = BASE_URL + "?" + urllib.parse.urlencode(params)

        request = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        with urllib.request.urlopen(request, timeout=30) as response:
            candles = json.loads(response.read().decode())

        if not candles:
            break

        all_candles.extend(candles)

        print("Candles downloaded:", len(all_candles))

        start_time = candles[-1][0] + 1

        if len(candles) < 1000:
            break

        time.sleep(0.3)

    if not all_candles:
        raise RuntimeError("No market data returned by Binance.")

    columns = [
        "Timestamp", "Open", "High", "Low", "Close", "Volume",
        "CloseTime", "QuoteVolume", "Trades",
        "TakerBuyBase", "TakerBuyQuote", "Ignore"
    ]

    df = pd.DataFrame(all_candles, columns=columns)

    df["Date"] = pd.to_datetime(
        df["Timestamp"],
        unit="ms",
        utc=True
    ).dt.tz_localize(None)

    df = df.set_index("Date")

    df = df[
        ["Open", "High", "Low", "Close", "Volume"]
    ].astype(float)

    df = df[~df.index.duplicated(keep="first")]
    df = df.sort_index()
    df = df.dropna()

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    df = df[
        df.index + pd.Timedelta(hours=4) <= now
    ]

    if df.empty:
        raise RuntimeError("Downloaded dataset contains no complete candles.")

    df.to_csv(output_file)

    print("\nDOWNLOAD COMPLETE")
    print("First candle:", df.index.min())
    print("Last candle:", df.index.max())
    print("Total candles:", len(df))
    print("Saved:", output_file)

    return df


if __name__ == "__main__":
    download_btc_data()
