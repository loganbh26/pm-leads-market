import requests
import pandas as pd
from datetime import datetime, timezone

BASE = "https://api.elections.kalshi.com/trade-api/v2"
pd.set_option("display.width", 200)
pd.set_option("display.max_colwidth", 80)

# 1) Older Fed markets from the historical database
r = requests.get(f"{BASE}/historical/markets",
                 params={"series_ticker": "KXFED", "limit": 200})
print("Historical status code:", r.status_code)
if r.ok:
    hist = pd.DataFrame(r.json().get("markets", []))
    print(f"Found {len(hist)} historical markets")
    if len(hist):
        print(hist[["ticker", "close_time", "result"]].head(10))
else:
    print(r.text[:500])

# 2) Daily odds history for ONE market (October meeting, 3.75 level)
ticker = "KXFED-26OCT-T3.75"
start = int(datetime(2026, 8, 1, tzinfo=timezone.utc).timestamp())
end = int(datetime(2026, 10, 29, tzinfo=timezone.utc).timestamp())

r = requests.get(f"{BASE}/series/KXFED/markets/{ticker}/candlesticks",
                 params={"start_ts": start, "end_ts": end, "period_interval": 1440})
print("\nCandlestick status code:", r.status_code)
if r.ok:
    candles = r.json().get("candlesticks", [])
    print(f"Got {len(candles)} daily candles")
    if candles:
        print("Fields in each candle:", list(candles[0].keys()))
        print("First candle:", candles[0])
else:
    print(r.text[:500])