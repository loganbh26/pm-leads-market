import numpy as np
import pandas as pd

sig = pd.read_csv("data/implied_rate_next.csv", parse_dates=["day", "meeting_day"])
px = pd.read_csv("data/etf_prices.csv", index_col=0, parse_dates=True)
rets = px.pct_change().dropna(how="all") * 100
td = rets.index

# Same signal construction as lead_lag.py
sig = sig.dropna(subset=["implied_chg"]).copy()
pos = td.searchsorted(sig["day"])
keep = pos < len(td)
sig = sig[keep]
sig["trade_day"] = td[pos[keep]]
k = sig.groupby("trade_day")["implied_chg"].sum().reindex(td).fillna(0) * 100

print(f"Noise threshold for daily correlations: about +/-{2 / np.sqrt(len(k)):.3f}\n")

rng = np.random.default_rng(42)
for threshold in [5, 10]:
    big = k[k.abs() >= threshold]
    print(f"=== Kalshi moves of {threshold}+ bps ({len(big)} days) ===")
    for etf in ["TLT", "SHY", "SPY", "QQQ", "IWM", "KRE", "XLRE"]:
        r = rets[etf].shift(-1).loc[big.index].to_numpy()
        dovish = (big < 0).to_numpy()
        ok = ~np.isnan(r)
        r, dovish = r[ok], dovish[ok]

        gap = r[dovish].mean() - r[~dovish].mean()
        shuffled = np.empty(10_000)
        for i in range(10_000):
            s = rng.permutation(dovish)
            shuffled[i] = r[s].mean() - r[~s].mean()
        p = (np.abs(shuffled) >= abs(gap)).mean()

        flag = "  <-- significant" if p < 0.05 else ""
        print(f"{etf:5s} dovish minus hawkish next-day gap: {gap:+.2f}%   p = {p:.3f}{flag}")
    print()