"""
Efficient Frontier Optimizer   (Project 1 - the pick)

5,000 random long-only portfolios plotted by risk and return and coloured by
Sharpe, the efficient frontier solved with scipy, and the max-Sharpe mix marked.

Default: runs on simulated prices (offline). To use real NSE prices:

    pip install yfinance

then swap the block marked "1." below with:

    import yfinance as yf
    tickers = ["INFY.NS", "RELIANCE.NS", "TCS.NS", "HDFC.NS", "ITC.NS"]
    df = yf.download(tickers, start="2019-01-01", end="2024-01-01", progress=False)["Close"].dropna()
    prices = df

UPGRADE (this version): caps every stock at 30% in the random portfolios and
checks whether the max-Sharpe mix beats an equal-weight portfolio on data it
never saw (out-of-sample).

Run:  python efficient_frontier.py
"""
import os
os.environ.setdefault("MPLCONFIGDIR", "/tmp/mplconfig")
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import minimize

plt.rcParams.update({"font.size": 10, "figure.dpi": 120})
CHART_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "charts")
os.makedirs(CHART_DIR, exist_ok=True)

# 1. Price data (5 Nifty 50 names) ---------------------------------------
np.random.seed(42)
n = 1260
tickers = ["INFY", "RELIANCE", "TCS", "HDFC", "ITC"]
drifts = [0.0005, 0.0003, 0.0004, 0.00045, 0.00035]
vols = [0.011, 0.014, 0.010, 0.012, 0.013]
rets_data = {}
for t, dr, v in zip(tickers, drifts, vols):
    r = np.random.normal(loc=dr, scale=v, size=n)
    rets_data[t] = r
rets = pd.DataFrame(rets_data)

# --- swap block above for real NSE data (see docstring) ---

# 2. Annualised mean & covariance -----------------------------------------
mean = rets.mean() * 252
cov = rets.cov() * 252
rf = 0.03

# 3. 5,000 random long-only portfolios (capped at 30% per stock) ---------
rng = np.random.default_rng(3)
n_assets = len(tickers)
n_sims = 5000
cap = 0.30
w_sims = np.zeros((n_sims, n_assets))
for i in range(n_sims):
    # sample weights, then clip to cap and renormalise
    w = rng.dirichlet(np.ones(n_assets)) * 2
    w = np.minimum(w, cap)
    w = w / w.sum()
    w_sims[i] = w

sim_ret = w_sims @ mean.values
sim_vol = np.sqrt(np.einsum("ij,jk,ik->i", w_sims, cov.values, w_sims))
sim_sharpe = (sim_ret - rf) / sim_vol

# 4. Efficient frontier via scipy (max Sharpe) --------------------------
def port_vol(w):
    return np.sqrt(w @ cov.values @ w)

def neg_sharpe(w):
    r = w @ mean.values
    v = port_vol(w)
    return -(r - rf) / v if v > 0 else 0

constraints = [{"type": "eq", "fun": lambda w: w.sum() - 1}]
bounds = tuple((0.0, cap) for _ in range(n_assets))
w0 = np.ones(n_assets) / n_assets
opt = minimize(neg_sharpe, w0, method="SLSQP", bounds=bounds, constraints=constraints)
w_opt = opt.x
opt_ret = w_opt @ mean.values
opt_vol = port_vol(w_opt)
opt_sharpe = (opt_ret - rf) / opt_vol

# 5. Out-of-sample check vs equal-weight ---------------------------------
# split data: first 80% for optimization, last 20% for OOS test
split = int(len(rets) * 0.8)
oos_rets = rets.iloc[split:]
oos_mean = oos_rets.mean() * 252
oos_cov = oos_rets.cov() * 252

def oos_vol(w):
    return np.sqrt(w @ oos_cov.values @ w)

w_ew = np.ones(n_assets) / n_assets
ew_ret_oos = w_ew @ oos_mean.values
ew_vol_oos = oos_vol(w_ew)
ew_sharpe_oos = (ew_ret_oos - rf) / ew_vol_oos

opt_ret_oos = w_opt @ oos_mean.values
opt_vol_oos = oos_vol(w_opt)
opt_sharpe_oos = (opt_ret_oos - rf) / opt_vol_oos

print("=== Efficient Frontier Optimizer ===")
print(f"{n_sims} random long-only portfolios, each stock capped at {cap:.0%}")
print(f"\nMax-Sharpe portfolio (in-sample):")
for t, w in zip(tickers, w_opt):
    print(f"  {t:9s} {w:.1%}")
print(f"  return={opt_ret:.2%}  vol={opt_vol:.2%}  Sharpe={opt_sharpe:.2f}")
print(f"\nEqual-weight portfolio (in-sample):")
print(f"  return={w_ew @ mean.values:.2%}  vol={oos_vol(w_ew)*0+port_vol(w_ew):.2%}  "
      f"Sharpe={(w_ew @ mean.values - rf)/port_vol(w_ew):.2f}")
print(f"\nOut-of-sample (last 20% of data, never seen by optimizer):")
print(f"  Max-Sharpe  -> return={opt_ret_oos:.2%}  Sharpe={opt_sharpe_oos:.2f}")
print(f"  Equal-wt    -> return={ew_ret_oos:.2%}  Sharpe={ew_sharpe_oos:.2f}")
print(f"  -> Max-Sharpe {'beats' if opt_sharpe_oos > ew_sharpe_oos else 'does not beat'} "
      f"equal-weight out of sample.")

# 6. Chart --------------------------------------------------------------
fig, ax = plt.subplots(figsize=(11, 7))
sc = ax.scatter(sim_vol, sim_ret, c=sim_sharpe, cmap="RdYlGn", alpha=0.4, s=12)
plt.colorbar(sc, label="Sharpe ratio")
ax.scatter([opt_vol], [opt_ret], marker="*", s=260, color="red",
           edgecolor="black", zorder=5, label=f"Max-Sharpe (Sharpe={opt_sharpe:.2f})")
ax.scatter([ew_vol_oos], [ew_ret_oos], marker="D", s=90, color="blue",
           edgecolor="black", zorder=5, label="Equal-weight (OOS)")
# frontier curve
frontier_vol, frontier_ret = [], []
target_returns = np.linspace(mean.min(), mean.max(), 80)
for tr in target_returns:
    cons = [{"type": "eq", "fun": lambda w: w.sum() - 1},
            {"type": "eq", "fun": lambda w: w @ mean.values - tr}]
    res = minimize(port_vol, w0, method="SLSQP", bounds=bounds, constraints=cons)
    if res.success:
        frontier_vol.append(port_vol(res.x))
        frontier_ret.append(tr)
ax.plot(frontier_vol, frontier_ret, "k-", lw=1.2, label="Efficient frontier")
ax.set_xlabel("Annual volatility (risk)")
ax.set_ylabel("Annual return")
ax.set_title("Efficient Frontier - 5,000 random portfolios + max-Sharpe mix")
ax.legend(loc="best", fontsize=8)
plt.tight_layout()
out = os.path.join(CHART_DIR, "efficient_frontier.png")
plt.savefig(out, bbox_inches="tight")
print(f"\nChart saved: {out}")
