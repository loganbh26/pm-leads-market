import requests
import pandas as pd
import yfinance as yf

BASE = "https://api.elections.kalshi.com/trade-api/v2"

def get_markets(series_ticker, status="settled"):
    r = requests.get(f"{BASE}/markets",
                     params={"series_ticker": series_ticker, "status": status, "limit": 200})
    r.raise_for_status()
    return pd.DataFrame(r.json()["markets"])

# Stock side
spy = yf.download("SPY", start="2024-01-01")
print(spy.tail())

# Prediction market side
markets = get_markets("KXFED")
print(f"Found {len(markets)} markets")
print(markets[["ticker", "title", "close_time", "result"]].head(20))