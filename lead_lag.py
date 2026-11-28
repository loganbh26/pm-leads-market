import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

sig = pd.read_csv("data/implied_rate_next.csv", parse_dates=["day", "meeting_day"])
px = pd.read_csv("data/etf_prices.csv", index_col=0, parse_dates=True)
rets = px.pct_change().dropna(how="all") * 100        # daily % returns
td = rets.index                                        # trading days only

# Kalshi trades every day, stocks only on weekdays.
# Assign each Kalshi day to the next trading day on or after it,
# so weekend odds moves get counted toward Monday.
sig = sig.dropna(subset=["implied_chg"]).copy()
pos = td.searchsorted(sig["day"])
keep = pos < len(td)
sig = sig[keep]
sig["trade_day"] = td[pos[keep]]

# Daily change in expected Fed rate, in basis points (1 bp = 0.01%)
k = sig.groupby("trade_day")["implied_chg"].sum().reindex(td).fillna(0) * 100

# ---------- Lead/lag correlations ----------
# lag +1 = Kalshi move today vs ETF return TOMORROW (Kalshi leading)
# lag -1 = Kalshi move today vs ETF return YESTERDAY (stocks leading)
lags = range(-3, 4)
table = pd.DataFrame({etf: [k.corr(rets[etf].shift(-lag)) for lag in lags]
                      for etf in rets.columns}, index=lags)
table.index.name = "lag (days)"
print("Correlation: Kalshi rate-odds change vs ETF return")
print("(positive lag = Kalshi moved FIRST)\n")
print(table.round(3).to_string())

# ---------- Big-move test ----------
big = k[k.abs() >= 5]   # days where expected rate moved 5+ bps
print(f"\nBig Kalshi move days (5+ bps): {len(big)}")
print("Average NEXT-day ETF return after those moves:\n")
for etf in ["TLT", "SHY", "SPY", "QQQ", "IWM", "KRE", "XLRE"]:
    nxt = rets[etf].shift(-1).loc[big.index]
    dov, hawk = nxt[big < 0], nxt[big > 0]
    print(f"{etf:5s} after dovish moves: {dov.mean():+.2f}% (n={len(dov)})   "
          f"after hawkish moves: {hawk.mean():+.2f}% (n={len(hawk)})")

# ---------- Heatmap ----------
fig, ax = plt.subplots(figsize=(11, 5))
im = ax.imshow(table.T, cmap="RdBu_r", vmin=-0.3, vmax=0.3, aspect="auto")
ax.set_xticks(range(len(table.index)), [str(l) for l in table.index])
ax.set_yticks(range(len(table.columns)), table.columns)
ax.set_xlabel("Lag in days (positive = Kalshi moved first)")
ax.set_title("Do Kalshi Fed odds lead ETF returns?")
for i, etf in enumerate(table.columns):
    for j, lag in enumerate(table.index):
        ax.text(j, i, f"{table.loc[lag, etf]:.2f}", ha="center", va="center", fontsize=8)
fig.colorbar(im, ax=ax, label="Correlation")
plt.tight_layout()
plt.savefig("charts/lead_lag_heatmap.png", dpi=150)
print("\nSaved chart to charts/lead_lag_heatmap.png")