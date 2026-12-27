"""
EWMA Crossover Backtest  (Project 5 - start here)

Long when the 20-day EWMA is above the 50-day, flat otherwise. Signals are
shifted one day so there is no lookahead bias, and the result is compared with
buy-and-hold.

Default: runs on simulated prices (offline). To use real NSE prices:

    pip install yfinance

then swap the block marked "1." below with:

    import yfinance as yf
    df = yf.download("INFY.NS", start="2019-01-01", end="2024-01-01", progress=False)
    prices = df["Close"].dropna()

UPGRADE (this version): charges 0.1% per trade (round-trip), tests spans other
than 20/50, and tunes the fast/slow spans on the first 2 years then reports
results on the last year only (no lookahead in the evaluation).

Run:  python ewma_backtest.py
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

# 1. Price data -----------------------------------------------------------
# Simulated GBM prices so the script runs offline. ~5 years of daily data.
np.random.seed(42)
n = 1825
ret = np.random.normal(loc=0.0004, scale=0.012, size=n)
prices = pd.Series(100 * np.exp(np.cumsum(ret)), name="price")

# --- swap block above for real NSE data (see docstring) ---

# 2. EWMA + signal (shifted 1 day, no lookahead) ------------------------
def ewma(series, span):
    return series.ewm(span=span, adjust=False).mean()

def backtest(prices, fast=20, slow=50, cost_bps=10):
    """cost_bps is per trade round-trip cost in basis points (0.1% = 10bp)."""
    cost = cost_bps / 1e4
    ef = ewma(prices, fast)
    es = ewma(prices, slow)
    signal = (ef > es).astype(float)          # 1 long, 0 flat
    position = signal.shift(1).fillna(0)      # shift 1 day - no lookahead
    strat_ret = position * prices.pct_change()
    # charge cost on every position change
    trade_changes = position.diff().abs().fillna(0)
    strat_ret = strat_ret - trade_changes * cost
    buyhold_ret = prices.pct_change()
    return strat_ret.dropna(), buyhold_ret.dropna(), position

# 3. Tune on first 2 years, evaluate on last year -------------------------
split = int(len(prices) * 0.8)
tune_prices = prices.iloc[:split]
test_prices = prices.iloc[split:]

best = None
for fast in [10, 15, 20, 25]:
    for slow in [40, 50, 60, 80]:
        if fast >= slow:
            continue
        s, b, _ = backtest(tune_prices, fast, slow)
        cum = (1 + s).prod()
        if best is None or cum > best["cum"]:
            best = {"fast": fast, "slow": slow, "cum": cum}

print("=== EWMA Crossover Backtest ===")
print(f"Tuned on first {split} days, evaluated on last {len(test_prices)} days")
print(f"Best spans (tune period): fast={best['fast']}  slow={best['slow']}")
print()

s_test, b_test, pos_test = backtest(test_prices, best["fast"], best["slow"])

def metrics(rets, label):
    cum = (1 + rets).prod() - 1
    ann = (1 + rets).prod() ** (252 / len(rets)) - 1
    vol = rets.std() * np.sqrt(252)
    sharpe = (ann - 0.03) / vol if vol > 0 else 0
    mdd = (rets.cumsum() - rets.cumsum().cummax()).min()
    print(f"{label:12s}  cumulative={cum:8.2%}  annual={ann:7.2%}  "
          f"vol={vol:6.2%}  Sharpe={sharpe:5.2f}  maxDD={mdd:7.2%}")

print("Test period (last year) results:")
metrics(s_test, "Strategy")
metrics(b_test, "Buy&Hold")
print()
print(f"Cost charged: 0.1% (10bp) per trade round-trip")
print(f"Trades executed: {int(pos_test.diff().abs().sum())}")

# 4. Chart --------------------------------------------------------------
fig, ax = plt.subplots(2, 1, figsize=(11, 7), sharex=True,
                       gridspec_kw={"height_ratios": [3, 1]})
ax[0].plot(test_prices.index, test_prices.values, label="Price", color="#1f3a5f", lw=1.2)
ax[0].plot(ewma(test_prices, best["fast"]).index, ewma(test_prices, best["fast"]).values,
           label=f"EWMA {best['fast']}", color="#e07b39", lw=1)
ax[0].plot(ewma(test_prices, best["slow"]).index, ewma(test_prices, best["slow"]).values,
           label=f"EWMA {best['slow']}", color="#3a7d44", lw=1)
ax[0].set_title(f"EWMA Crossover Backtest - fast={best['fast']}, slow={best['slow']} (test year)")
ax[0].legend(loc="best")
ax[0].set_ylabel("Price")
ax[1].fill_between(s_test.index, s_test.values * 100, 0, alpha=0.4, color="#2a6fb5")
ax[1].set_title("Strategy daily returns (%)")
ax[1].set_ylabel("Daily return %")
ax[1].axhline(0, color="gray", lw=0.6)
plt.tight_layout()
out = os.path.join(CHART_DIR, "ewma_backtest.png")
plt.savefig(out, bbox_inches="tight")
print(f"\nChart saved: {out}")
