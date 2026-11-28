import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

os.makedirs("charts", exist_ok=True)

# ---------- Load Kalshi candles ----------
df = pd.read_csv("data/kalshi_fed_candles.csv", parse_dates=["date", "meeting_time"])

# Candle timestamps mark the END of a day (midnight ET), so shift back 1 second
# to label each candle with the day it actually covers
df["day"] = (df["date"] - pd.Timedelta(seconds=1)).dt.tz_convert("America/New_York") \
                .dt.tz_localize(None).dt.normalize()
df["meeting_day"] = df["meeting_time"].dt.tz_convert("America/New_York") \
                .dt.tz_localize(None).dt.normalize()

# Probability estimate: bid/ask midpoint if the spread is tight,
# otherwise the day's last trade, otherwise the most recent trade before that day
mid = (df["bid"] + df["ask"]) / 2
tight = (df["ask"] - df["bid"]) <= 0.10
df["prob"] = mid.where(tight, df["close"]).fillna(df["previous"])
df = df.dropna(subset=["prob", "strike"])
df = df[df["day"] >= "2022-01-01"]


# ---------- Ladder -> expected rate ----------
def implied_rate(g):
    """Each market = P(rate > strike). Add up the probability mass
    across the ladder to get the market's expected rate."""
    g = g.sort_values("strike")
    if len(g) < 3:
        return None
    k = g["strike"].to_numpy()
    p = g["prob"].clip(0, 1).to_numpy()
    p = np.maximum.accumulate(p[::-1])[::-1]   # P(rate > k) can't rise as k rises
    steps = np.append(np.diff(k), 0.25)
    return k[0] + (steps * p).sum()


rows = []
for (event, day), g in df.groupby(["event", "day"]):
    r = implied_rate(g)
    if r is not None:
        rows.append({"event": event, "day": day,
                     "meeting_day": g["meeting_day"].iloc[0], "implied_rate": r})
imp = pd.DataFrame(rows).sort_values(["event", "day"])

# Daily change within the SAME meeting (so switching meetings doesn't fake a jump)
imp["implied_chg"] = imp.groupby("event")["implied_rate"].diff()

# For each day, keep only the next upcoming meeting
nxt = (imp[imp["day"] <= imp["meeting_day"]]
       .sort_values(["day", "meeting_day"])
       .groupby("day").first()
       .reset_index())
nxt.to_csv("data/implied_rate_next.csv", index=False)
print(f"Built daily signal: {len(nxt)} days, {nxt['day'].min().date()} to {nxt['day'].max().date()}")


# ---------- Sanity check: does the final implied rate match what actually happened? ----------
# "Above X" resolving yes means the rate landed one step (0.25) above the highest yes strike
actual = (df[df["result"] == "yes"].groupby("event")["strike"].max()
          .add(0.25).rename("actual_rate"))
final = (imp[imp["day"] < imp["meeting_day"]]
         .sort_values("day").groupby("event").last()[["meeting_day", "implied_rate"]])
check = final.join(actual, how="inner").sort_values("meeting_day")
check["error"] = check["implied_rate"] - check["actual_rate"]
check["meeting_day"] = check["meeting_day"].dt.date
print("\nDay-before-meeting implied rate vs. actual outcome (last 12 meetings):")
print(check.tail(12).round(3).to_string())
print(f"\nMeetings checked: {len(check)}")
print(f"Average absolute error: {check['error'].abs().mean():.3f} percentage points")


# ---------- First chart ----------
px = pd.read_csv("data/etf_prices.csv", index_col=0, parse_dates=True)

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
ax1.plot(nxt["day"], nxt["implied_rate"], color="tab:blue")
ax1.set_ylabel("Expected Fed rate (%)")
ax1.set_title("Kalshi: market-implied rate for the next Fed meeting")
ax2.plot(px.index, px["TLT"], color="tab:orange")
ax2.set_ylabel("TLT price ($)")
ax2.set_title("TLT: 20+ year Treasury bond ETF")
plt.tight_layout()
plt.savefig("charts/implied_rate_vs_tlt.png", dpi=150)
print("\nSaved chart to charts/implied_rate_vs_tlt.png")