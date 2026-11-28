import requests
import pandas as pd

df = pd.read_csv("data/kalshi_fed_candles.csv")
df["prefix"] = df["event"].str.split("-").str[0]

print("Share of rows that have each value, old (FED) vs new (KXFED):")
print(df[["close", "bid", "ask", "strike"]].notna().groupby(df["prefix"]).mean().round(2))

# Look at one raw candle from an old market, straight from the API
t = df[df["prefix"] == "FED"]["ticker"].iloc[-1]
m = pd.read_csv("data/kalshi_fed_markets.csv").set_index("ticker").loc[t]
end = int(pd.Timestamp(m["close_time"]).timestamp())
start = end - 30 * 86400
r = requests.get(
    f"https://api.elections.kalshi.com/trade-api/v2/historical/markets/{t}/candlesticks",
    params={"start_ts": start, "end_ts": end, "period_interval": 1440})
print(f"\nRaw candle for {t} (status {r.status_code}):")
candles = r.json().get("candlesticks", [])
print(candles[-1] if candles else r.text[:500])