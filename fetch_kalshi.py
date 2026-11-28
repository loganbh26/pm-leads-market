import os
import time
import requests
import pandas as pd

BASE = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = "KXFED"
os.makedirs("data", exist_ok=True)


def get(url, params):
    """GET with automatic retry if Kalshi says we're going too fast (429)."""
    for attempt in range(5):
        r = requests.get(url, params=params)
        if r.status_code != 429:
            return r
        time.sleep(2 ** attempt)
    return r


def get_all_markets(path, params):
    """Follow the cursor through every page of results."""
    out, cursor = [], None
    while True:
        p = dict(params, limit=200)
        if cursor:
            p["cursor"] = cursor
        r = get(f"{BASE}{path}", p)
        r.raise_for_status()
        js = r.json()
        out += js.get("markets", [])
        cursor = js.get("cursor")
        if not cursor:
            break
        time.sleep(0.2)
    return out


def get_candles(m):
    """Daily odds history for one market. Tries live endpoint, then historical."""
    t = m["ticker"]
    end = int(pd.Timestamp(m["close_time"]).timestamp())
    start = int(pd.Timestamp(m["open_time"]).timestamp()) if m.get("open_time") else end - 180 * 86400
    params = {"start_ts": start, "end_ts": end, "period_interval": 1440}
    for url in [f"{BASE}/series/{SERIES}/markets/{t}/candlesticks",
                f"{BASE}/historical/markets/{t}/candlesticks"]:
        r = get(url, params)
        if r.ok and r.json().get("candlesticks"):
            return r.json()["candlesticks"]
    return []


def to_float(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def pick(d, key):
    """Kalshi's new format uses 'close_dollars', the old format uses 'close'."""
    if not d:
        return None
    return to_float(d.get(f"{key}_dollars", d.get(key)))


# 1) Collect every market (historical + live), remove duplicates
print("Collecting markets...")
markets = get_all_markets("/historical/markets", {"series_ticker": SERIES})
markets += get_all_markets("/markets", {"series_ticker": SERIES})
markets = list({m["ticker"]: m for m in markets}.values())
print(f"Total unique markets: {len(markets)}")
pd.DataFrame(markets).to_csv("data/kalshi_fed_markets.csv", index=False)

# 2) Pull daily candles for each market
rows = []
for i, m in enumerate(markets, 1):
    try:
        strike = float(m["ticker"].split("-T")[-1])
    except ValueError:
        strike = None
    for c in get_candles(m):
        price = c.get("price") or {}
        bid = c.get("yes_bid") or {}
        ask = c.get("yes_ask") or {}
        rows.append({
            "ticker": m["ticker"],
            "event": m.get("event_ticker"),
            "strike": strike,
            "date": pd.to_datetime(c["end_period_ts"], unit="s", utc=True),
            "close": pick(price, "close"),
            "previous": pick(price, "previous"),
            "bid": pick(bid, "close"),
            "ask": pick(ask, "close"),
            "volume": to_float(c.get("volume_fp", c.get("volume"))),
            "open_interest": to_float(c.get("open_interest_fp", c.get("open_interest"))),
            "result": m.get("result"),
            "meeting_time": m["close_time"],
        })
    if i % 25 == 0:
        print(f"  {i}/{len(markets)} markets done, {len(rows)} candles so far")
    time.sleep(0.15)

df = pd.DataFrame(rows)
df.to_csv("data/kalshi_fed_candles.csv", index=False)

# 3) Summary
print("\nDONE")
print(f"Candles saved: {len(df)}")
print(f"Meetings covered: {df['event'].nunique()}")
print(f"Date range: {df['date'].min()} to {df['date'].max()}")
print(df.groupby("event").size().sort_index().to_string())