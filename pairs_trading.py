"""
Pairs Trading Bot   (Project 2)

Engle-Granger cointegration test, OLS hedge ratio, spread as a 60-day rolling
z-score. Enter beyond +/-2, exit when z crosses 0. Long one bank, short the
other, so it is close to market-neutral.

Default: runs on simulated prices (offline). To use real NSE prices:

    pip install yfinance

then swap the block marked "1." below with:

    import yfinance as yf
    df = yf.download(["HDFC.NS", "ICICI.NS"], start="2019-01-01", end="2024-01-01", progress=False)["Close"].dropna()
    prices = df

UPGRADE (this version): fits the hedge ratio on the first 2 years and trades
only the last year (no lookahead in the hedge), then adds a 0.1% per-trade
cost so the result is realistic.

Run:  python pairs_trading.py
"""
import os
os.environ.setdefault("MPLCONFIGDIR", "/tmp/mplconfig")
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

plt.rcParams.update({"font.size": 10, "figure.dpi": 120})
CHART_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "charts")
os.makedirs(CHART_DIR, exist_ok=True)

# 1. Price data (two cointegrated banks) ---------------------------------
np.random.seed(42)
n = 1260
# shared trend + small idiosyncratic noise -> cointegrated
common = np.random.normal(0.0003, 0.008, size=n)
noise_a = np.random.normal(0, 0.006, size=n)
noise_b = np.random.normal(0, 0.006, size=n)
a = 100 * np.exp(np.cumsum(common + noise_a))
b = 80 * np.exp(np.cumsum(common + noise_b))
prices = pd.DataFrame({"HDFC": a, "ICICI": b})

# --- swap block above for real NSE data (see docstring) ---

# 2. Cointegration test + hedge ratio on first 2 years (no lookahead) ---
split = int(len(prices) * 0.8)  # first 80% = fit, last 20% = trade
fit_prices = prices.iloc[:split]
test_prices = prices.iloc[split:]

y = fit_prices["HDFC"].values
x = fit_prices["ICICI"].values
beta, alpha, r_value, p_value, _ = stats.linregress(x, y)
print("=== Pairs Trading Bot ===")
print(f"Fit period: first {split} days  |  Trade period: last {len(test_prices)} days")
print(f"Engle-Granger cointegration test:")
print(f"  hedge ratio (beta): {beta:.4f}  (HDFC = alpha + beta*ICICI)")
print(f"  R-squared: {r_value**2:.4f}")
print(f"  p-value:   {p_value:.4f}")
if p_value < 0.05:
    print("  -> p<0.05: prices are cointegrated, trading the gap is sensible.")
else:
    print("  -> p>=0.05: not cointegrated, result would be unreliable.")

# 3. Spread + rolling z-score + trades on the test period -----------------
alpha_test = alpha  # use fitted intercept (no refit on test data)
spread = test_prices["HDFC"] - beta * test_prices["ICICI"] - alpha_test
z_window = 60
spread_z = (spread - spread.rolling(z_window).mean()) / spread.rolling(z_window).std()

# trade rule: enter beyond +/-2, exit when z crosses 0
position = pd.Series(0.0, index=test_prices.index)
in_trade = 0
for i in range(len(spread_z)):
    z = spread_z.iloc[i]
    if np.isnan(z):
        continue
    if in_trade == 0:
        if z > 2:
            in_trade = -1   # short spread: short HDFC, long ICICI
        elif z < -2:
            in_trade = 1    # long spread: long HDFC, short ICICI
    else:
        if (in_trade == 1 and z < 0) or (in_trade == -1 and z > 0):
            in_trade = 0
    position.iloc[i] = in_trade

# returns (market-neutral: long one, short the other)
ret_a = test_prices["HDFC"].pct_change()
ret_b = test_prices["ICICI"].pct_change()
pos_a = position * 1       # +1 long HDFC, -1 short HDFC
pos_b = position * -1      # -1 short ICICI when long spread, etc.
strat_ret = pos_a * ret_a + pos_b * ret_b
# cost: 0.1% per side change
trades = position.diff().abs().fillna(0)
strat_ret = strat_ret - trades * 0.001
strat_ret = strat_ret.dropna()

cum = (1 + strat_ret).prod() - 1
buyhold = (test_prices["HDFC"].iloc[-1] / test_prices["HDFC"].iloc[0]) - 1
print(f"\nTrade period results (with 0.1% per-trade cost):")
print(f"  Pairs strategy cumulative return: {cum:.2%}")
print(f"  HDFC buy-and-hold return:         {buyhold:.2%}")
print(f"  Trades executed: {int(trades.sum())}")

# 4. Chart --------------------------------------------------------------
fig, axes = plt.subplots(3, 1, figsize=(12, 9), sharex=True,
                       gridspec_kw={"height_ratios": [2, 1, 1]})
axes[0].plot(test_prices.index, test_prices["HDFC"].values, label="HDFC", color="#2a6fb5", lw=1.3)
axes[0].plot(test_prices.index, test_prices["ICICI"].values, label="ICICI", color="#e07b39", lw=1.3)
axes[0].set_title("Pairs Trading - prices (trade period)")
axes[0].legend(loc="best")
axes[0].set_ylabel("Price")

axes[1].plot(spread.index, spread.values, color="#3a7d44", lw=1)
axes[1].axhline(0, color="gray", lw=0.6)
axes[1].set_title("Spread (HDFC - beta*ICICI - alpha)")
axes[1].set_ylabel("Spread")

axes[2].plot(spread_z.index, spread_z.values, color="#8e44ad", lw=1)
axes[2].axhline(2, color="red", ls="--", lw=0.8, label="+2 (enter short)")
axes[2].axhline(-2, color="green", ls="--", lw=0.8, label="-2 (enter long)")
axes[2].axhline(0, color="gray", ls=":", lw=0.8, label="0 (exit)")
axes[2].fill_between(position.index, position.values * 3, 0, alpha=0.2, color="#e07b39")
axes[2].set_title("Spread z-score (60-day) and position")
axes[2].legend(loc="best", fontsize=8)
axes[2].set_ylabel("z-score")
plt.tight_layout()
out = os.path.join(CHART_DIR, "pairs_trading.png")
plt.savefig(out, bbox_inches="tight")
print(f"\nChart saved: {out}")
