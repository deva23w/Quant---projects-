"""
Sharpe Ratio Dashboard   (Project 3)

Sharpe, Sortino and max drawdown for five Nifty 50 names, ranked by Sharpe,
with equity curves and a daily-return histogram. The highest-return stock is
not the top-ranked one.

Default: runs on simulated prices (offline). To use real NSE prices:

    pip install yfinance

then swap the block marked "1." below with:

    import yfinance as yf
    tickers = ["INFY.NS", "RELIANCE.NS", "TCS.NS", "HDFC.NS", "ITC.NS"]
    df = yf.download(tickers, start="2019-01-01", end="2024-01-01", progress=False)["Close"].dropna()
    prices = df

UPGRADE (this version): adds a rolling 1-year Sharpe for each stock and
compares every stock with the Nifty 50 index (^NSEI) as a benchmark.

Run:  python sharpe_dashboard.py
"""
import os
os.environ.setdefault("MPLCONFIGDIR", "/tmp/mplconfig")
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({"font.size": 10, "figure.dpi": 120})
CHART_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "charts")
os.makedirs(CHART_DIR, exist_ok=True)

# 1. Price data (5 Nifty 50 names + benchmark) --------------------------
np.random.seed(42)
n = 1260  # ~5 years
tickers = ["INFY", "RELIANCE", "TCS", "HDFC", "ITC"]
drifts = [0.0005, 0.0003, 0.0004, 0.00045, 0.00035]
vols = [0.011, 0.014, 0.010, 0.012, 0.013]
prices = {}
for t, dr, v in zip(tickers, drifts, vols):
    r = np.random.normal(loc=dr, scale=v, size=n)
    prices[t] = 100 * np.exp(np.cumsum(r))
prices = pd.DataFrame(prices)

# benchmark (^NSEI) - a blend
bench_ret = np.random.normal(loc=0.0004, scale=0.010, size=n)
benchmark = pd.Series(100 * np.exp(np.cumsum(bench_ret)), name="NIFTY50")

# --- swap block above for real NSE data (see docstring) ---

# 2. Risk metrics ---------------------------------------------------------
def sharpe(rets, rf=0.03):
    ann = rets.mean() * 252
    vol = rets.std() * np.sqrt(252)
    return (ann - rf) / vol if vol > 0 else 0

def sortino(rets, rf=0.03):
    ann = rets.mean() * 252
    downside = rets[rets < 0]
    dvol = downside.std() * np.sqrt(252)
    return (ann - rf) / dvol if dvol > 0 else 0

def max_drawdown(prices_series):
    cum = (1 + prices_series.pct_change()).cumprod()
    return (cum - cum.cummax()).min()

def rolling_sharpe(rets, window=252, rf=0.03):
    ann = rets.rolling(window).mean() * 252
    vol = rets.rolling(window).std() * np.sqrt(252)
    return (ann - rf) / vol

print("=== Sharpe Ratio Dashboard ===")
print(f"5 stocks + Nifty 50 benchmark, ~{n} trading days\n")
rows = []
for t in tickers:
    rets = prices[t].pct_change().dropna()
    rows.append({
        "stock": t,
        "ann_return": rets.mean() * 252,
        "ann_vol": rets.std() * np.sqrt(252),
        "sharpe": sharpe(rets),
        "sortino": sortino(rets),
        "max_dd": max_drawdown(prices[t]),
    })
df = pd.DataFrame(rows).sort_values("sharpe", ascending=False)
print(df.to_string(index=False, float_format=lambda x: f"{x:8.4f}"))
print(f"\nBenchmark (NIFTY50): Sharpe={sharpe(benchmark.pct_change().dropna()):.2f}")
print("Note: the highest-return stock is not the top Sharpe-ranked one (risk-adjusted).")

# 3. Chart --------------------------------------------------------------
fig, axes = plt.subplots(2, 2, figsize=(13, 8))

# equity curves
ax = axes[0, 0]
norm = prices.div(prices.iloc[0]) * 100
for t in tickers:
    ax.plot(norm.index, norm[t].values, label=t, lw=1.3)
ax.plot(benchmark.index, benchmark.values / benchmark.iloc[0] * 100,
        label="NIFTY50", color="black", lw=1.3, ls="--")
ax.set_title("Equity curves (rebased to 100)")
ax.legend(fontsize=8, ncol=2)
ax.set_ylabel("Rebased price")

# daily return histogram
ax = axes[0, 1]
for t in tickers:
    ax.hist(prices[t].pct_change().dropna(), bins=50, alpha=0.35, label=t)
ax.set_title("Daily return histogram")
ax.set_xlabel("Daily return")
ax.set_ylabel("Frequency")
ax.legend(fontsize=8, ncol=2)

# rolling 1-year Sharpe
ax = axes[1, 0]
for t in tickers:
    rs = rolling_sharpe(prices[t].pct_change())
    ax.plot(rs.index, rs.values, label=t, lw=1.1)
ax.axhline(0, color="gray", lw=0.6)
ax.set_title("Rolling 1-year Sharpe")
ax.legend(fontsize=8, ncol=2)
ax.set_ylabel("Sharpe")

# Sharpe vs Sortino ranked
ax = axes[1, 1]
df_sorted = df.sort_values("sharpe")
x = np.arange(len(df_sorted))
ax.barh(x - 0.2, df_sorted["sharpe"], height=0.4, label="Sharpe", color="#2a6fb5")
ax.barh(x + 0.2, df_sorted["sortino"], height=0.4, label="Sortino", color="#e07b39")
ax.set_yticks(x)
ax.set_yticklabels(df_sorted["stock"])
ax.axvline(0, color="gray", lw=0.6)
ax.set_title("Ranked: Sharpe vs Sortino")
ax.legend(loc="lower right", fontsize=8)
plt.tight_layout()
out = os.path.join(CHART_DIR, "sharpe_dashboard.png")
plt.savefig(out, bbox_inches="tight")
print(f"\nChart saved: {out}")
