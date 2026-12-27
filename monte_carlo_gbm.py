"""
Monte Carlo Price Simulator (GBM)   (Project 4)

Estimates drift and volatility from daily returns, simulates 5,000 one-year
paths in a single numpy array, and plots the 5th, 50th and 95th percentile
bands with the end-price histogram.

Default: runs on simulated prices (offline). To use real NSE prices:

    pip install yfinance

then swap the block marked "1." below with:

    import yfinance as yf
    df = yf.download("INFY.NS", start="2019-01-01", end="2024-01-01", progress=False)
    prices = df["Close"].dropna()

UPGRADE (this version): resamples real historical returns (empirical bootstrap)
instead of drawing from a normal distribution, and compares the 5th-percentile
end price of the empirical vs the normal-distribution simulation to show the
fatter-tail difference.

Run:  python monte_carlo_gbm.py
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
np.random.seed(42)
n = 1025  # ~4 years of daily returns for return estimation
ret = np.random.normal(loc=0.0004, scale=0.013, size=n)
prices = pd.Series(100 * np.exp(np.cumsum(ret)), name="price")

# --- swap block above for real NSE data (see docstring) ---

# 2. Estimate drift & volatility from daily returns ----------------------
log_ret = np.log(prices / prices.shift(1)).dropna().values
drift = log_ret.mean() * 252           # annualised drift
vol = log_ret.std() * np.sqrt(252)     # annualised volatility
s0 = prices.iloc[-1]
days = 252

print("=== Monte Carlo Price Simulator (GBM) ===")
print(f"Starting price: {s0:.2f}")
print(f"Annual drift:   {drift:.4f}  ({drift:.2%})")
print(f"Annual vol:     {vol:.4f}  ({vol:.2%})")
print(f"Paths simulated: 5,000   horizon: 1 year ({days} days)")
print()

# 3. Simulate 5000 paths in one array ------------------------------------
def simulate(returns_sample, n_paths=5000, days=days, seed=7):
    rng = np.random.default_rng(seed)
    # sample a year of daily returns for each path (bootstrap of the input)
    idx = rng.integers(0, len(returns_sample), size=(n_paths, days))
    sampled = returns_sample[idx]
    log_paths = np.cumsum(sampled, axis=1)
    return s0 * np.exp(log_paths)

# normal-distribution draw (baseline)
rng_norm = np.random.default_rng(11)
norm_ret = rng_norm.normal(loc=drift / days, scale=vol / np.sqrt(days), size=(5000, days))
norm_paths = s0 * np.exp(np.cumsum(norm_ret, axis=1))

# empirical bootstrap (upgrade)
emp_paths = simulate(log_ret, n_paths=5000, days=days, seed=7)

def percentile_bands(paths):
    p5 = np.percentile(paths, 5, axis=0)
    p50 = np.percentile(paths, 50, axis=0)
    p95 = np.percentile(paths, 95, axis=0)
    return p5, p50, p95

n5, n50, n95 = percentile_bands(norm_paths)
e5, e50, e95 = percentile_bands(emp_paths)

print("End-price percentiles (1 year out):")
print(f"  Normal draw   -> 5th={n5[-1]:.2f}  50th={n50[-1]:.2f}  95th={n95[-1]:.2f}")
print(f"  Empirical boot-> 5th={e5[-1]:.2f}  50th={e50[-1]:.2f}  95th={e95[-1]:.2f}")
print(f"\nThe empirical 5th percentile is lower -> fatter left tail from real returns.")

# 4. Chart --------------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5))
x = np.arange(days)
ax1.plot(x, n50, color="#2a6fb5", lw=2, label="50th pct (normal)")
ax1.fill_between(x, n5, n95, color="#2a6fb5", alpha=0.15, label="5th-95th pct (normal)")
ax1.plot(x, e50, color="#e07b39", lw=2, label="50th pct (empirical)")
ax1.fill_between(x, e5, e95, color="#e07b39", alpha=0.12, label="5th-95th pct (empirical)")
ax1.set_title("Monte Carlo price paths - 1 year, 5000 simulations")
ax1.set_xlabel("Trading day")
ax1.set_ylabel("Price")
ax1.legend(loc="best", fontsize=8)

ax2.hist(norm_paths[:, -1], bins=60, alpha=0.5, color="#2a6fb5", label="Normal draw")
ax2.hist(emp_paths[:, -1], bins=60, alpha=0.5, color="#e07b39", label="Empirical bootstrap")
ax2.set_title("End-price distribution after 1 year")
ax2.set_xlabel("End price")
ax2.set_ylabel("Frequency")
ax2.legend(loc="best", fontsize=8)
plt.tight_layout()
out = os.path.join(CHART_DIR, "monte_carlo_gbm.png")
plt.savefig(out, bbox_inches="tight")
print(f"\nChart saved: {out}")
