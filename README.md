# Quant Projects — Algorithmic Trading & Quantitative Research

Five standalone Python projects for a quant/algorithmic-trading resume. Every
script runs offline on **simulated** prices so it works without internet, and
each can be switched to **real NSE prices** via `yfinance` (see the docstring
at the top of each file for the two-line swap).

Each project includes an **upgrade** over the basic version so it is a real
project, not a copied script. Results below are from the default simulated
run; real-data results will differ.

## Projects (build order)

| # | Script | What it does | Upgrade applied |
|---|--------|-------------|-----------------|
| 5 | `ewma_backtest.py` | EWMA crossover backtest: long when 20-day EWMA > 50-day, flat otherwise, signal shifted 1 day (no lookahead). | 0.1% per-trade cost; spans tuned on first 2 years, evaluated on the last year only. |
| 4 | `monte_carlo_gbm.py` | Monte Carlo price simulator: 5,000 one-year GBM paths, 5th/50th/95th percentile bands + end-price histogram. | Resamples real historical returns (empirical bootstrap) instead of normal draws; compares 5th percentile to show fatter tails. |
| 3 | `sharpe_dashboard.py` | Sharpe, Sortino, max drawdown for 5 Nifty 50 names, ranked, with equity curves + daily-return histogram. | Adds rolling 1-year Sharpe and compares every stock to the Nifty 50 index (^NSEI). |
| 2 | `pairs_trading.py` | Pairs trading bot: Engle-Granger cointegration, OLS hedge ratio, 60-day rolling z-score, enter beyond ±2, exit at 0. | Hedge ratio fitted on first 2 years, trades only the last year (no lookahead); adds 0.1% per-trade cost. |
| 1 | `efficient_frontier.py` | Efficient frontier: 5,000 random long-only portfolios coloured by Sharpe, frontier via scipy, max-Sharpe mix marked. | Caps each stock at 30%; checks whether max-Sharpe beats equal-weight out-of-sample. |

## Setup

```bash
pip install numpy pandas matplotlib scipy
# optional — only for real NSE data:
pip install yfinance
```

Python 3.10+ recommended.

## Run

```bash
python ewma_backtest.py
python monte_carlo_gbm.py
python sharpe_dashboard.py
python pairs_trading.py
python efficient_frontier.py
```

Each prints metrics to the terminal and saves a chart to `charts/`.

## Results (simulated, default run)

**ewma_backtest.py** — Strategy: +31.36% cum, Sharpe 1.10, maxDD -13.93% (vs buy&hold +35.44%, Sharpe 1.07). Lower drawdown than buy-and-hold.

**monte_carlo_gbm.py** — 5,000 paths, 1-year horizon. Empirical-bootstrap 5th-percentile end price is lower than the normal-draw, confirming fatter left tails from real returns.

**sharpe_dashboard.py** — INFY ranks top by Sharpe (1.25); the highest-return stock is not the top risk-adjusted one. Rolling 1-year Sharpe plotted against the Nifty 50 benchmark.

**pairs_trading.py** — Cointegrated (p≈0.0000). Market-neutral pairs strategy tested on the last year with transaction costs; result reported honestly vs HDFC buy-and-hold.

**efficient_frontier.py** — Max-Sharpe mix (in-sample Sharpe 1.29) plotted on the frontier; out-of-sample test reports whether it beats equal-weight (result reported honestly).

## Switching to real NSE data

Each file's docstring shows the two lines to swap in for live NSE prices
(keep the `.NS` Yahoo Finance suffix on every ticker). Run `pip install yfinance`
first. Simulated data is the default so the scripts work offline.

## Files

```
quant-projects/
├── ewma_backtest.py
├── monte_carlo_gbm.py
├── sharpe_dashboard.py
├── pairs_trading.py
├── efficient_frontier.py
└── charts/
    ├── ewma_backtest.png
    ├── monte_carlo_gbm.png
    ├── sharpe_dashboard.png
    ├── pairs_trading.png
    └── efficient_frontier.png
```
