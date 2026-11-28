# Do Prediction Markets See It First?

Testing whether Kalshi's Fed rate prediction markets move before the stock and bond markets, using 100K+ daily market snapshots across 38 FOMC meetings (2022 to 2026).

![Kalshi implied rate vs TLT](charts/implied_rate_vs_tlt.png)

## The question

Kalshi lets people trade on what the Federal Reserve will do at each meeting. If those traders react to new information faster than Wall Street, their odds should move before rate-sensitive stocks and bonds do. This project tests whether that actually happens.

## Key findings so far

**1. Kalshi is very accurate about the Fed.**
I converted each meeting's ladder of contracts ("Will the rate be above 3.50%?", "above 3.75%?", and so on) into a single market-implied expected rate. The day before each meeting, it landed within an average of **0.034 percentage points** of the actual decision across 38 meetings.

**2. The bond market moves first.**
Short-term Treasury ETFs (SHY, IEF) moved about a day *before* Kalshi odds did (correlation of -0.09 at a one-day lag, above the noise threshold of about ±0.057). On ordinary days, Kalshi traders appear to follow the bond market, not lead it.

**3. Stocks may lag behind Kalshi on moderate moves.**
After days when Kalshi's expected rate shifted 5+ basis points, SPY, QQQ, and IWM did better the next day after dovish moves than after hawkish ones, by 0.42% to 0.57%. A permutation test put this at p ≈ 0.01 to 0.02.

**Caveats:** the effect weakened and lost significance on the largest (10+ bps) moves, 14 tests were run so some false positives are expected, and the next-day returns are measured close to close even though Kalshi's trading day ends after the stock market closes. These are being tested next.

![Lead-lag heatmap](charts/lead_lag_heatmap.png)

## How it works

| Script | What it does |
|---|---|
| `fetch_kalshi.py` | Pulls every Kalshi Fed market (live and historical endpoints, paginated) and its daily price history. Handles rate limits and a format change in Kalshi's API between old and new markets. |
| `fetch_stocks.py` | Downloads daily prices for 10 rate-sensitive ETFs (SPY, QQQ, IWM, TLT, IEF, SHY, XLF, KRE, XLRE, XLU). |
| `build_signal.py` | Converts each meeting's contract ladder into a daily market-implied Fed rate and validates it against actual outcomes. |
| `lead_lag.py` | Measures correlations between Kalshi odds changes and ETF returns from 3 days before to 3 days after. |
| `significance.py` | Runs permutation tests (10,000 shuffles) on next-day returns after large odds moves. |

## Next steps

- Re-test with realistic timing (trade at the next day's open, not the prior close)
- Engineer features and train a walk-forward ML model (logistic regression, then XGBoost)
- Backtest a strategy with trading costs against buy-and-hold

## Run it yourself

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
mkdir -p data charts
python fetch_kalshi.py
python fetch_stocks.py
python build_signal.py
python lead_lag.py
python significance.py
```

## Tools

Python, pandas, NumPy, Matplotlib, Kalshi API, yfinance

*Research project. Results are historical and not investment advice.*
