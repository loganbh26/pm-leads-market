import yfinance as yf

# Rate-sensitive ETFs we'll test against the Kalshi odds
TICKERS = {
    "SPY":  "S&P 500",
    "QQQ":  "Nasdaq 100 (growth/tech)",
    "IWM":  "Small caps",
    "TLT":  "20+ yr Treasury bonds",
    "IEF":  "7-10 yr Treasury bonds",
    "SHY":  "1-3 yr Treasury bonds",
    "XLF":  "Financials",
    "KRE":  "Regional banks",
    "XLRE": "Real estate",
    "XLU":  "Utilities",
}

px = yf.download(list(TICKERS), start="2022-01-01",
                 auto_adjust=True, progress=False)["Close"]
px.to_csv("data/etf_prices.csv")

print(f"Saved {px.shape[0]} trading days x {px.shape[1]} ETFs")
print(f"Date range: {px.index.min().date()} to {px.index.max().date()}")
print("\nMissing values per ETF:")
print(px.isna().sum().to_string())
print("\nLast 3 days:")
print(px.tail(3).round(2))